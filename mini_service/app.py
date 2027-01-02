import os
import sqlite3
from pathlib import Path

from flask import Flask, g, jsonify, request

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("MINI_DB_PATH", BASE_DIR / "posts.db"))

TOKEN_USER_MAP = {
    "test-token": 1,
    "user2-token": 2,
}

TITLE_MAX_LEN = 100
BODY_MAX_LEN = 1000

app = Flask(__name__)
app.json.ensure_ascii = False


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.execute("PRAGMA busy_timeout = 10000")
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS idempotency_keys (
            key TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            PRIMARY KEY (key, user_id)
        )
        """
    )
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_posts_user_title
        ON posts (user_id, title)
        """
    )
    conn.commit()
    conn.close()


def get_current_user_id():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth.split(" ", 1)[1].strip()
    return TOKEN_USER_MAP.get(token)


def require_auth():
    user_id = get_current_user_id()
    if user_id is None:
        return None, (jsonify({"error": "unauthorized"}), 401)
    return user_id, None


@app.route("/posts", methods=["POST"])
def create_post():
    current_user_id, error = require_auth()
    if error:
        return error

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "request body must be a JSON object"}), 400

    title = data.get("title")
    body = data.get("body")
    user_id = data.get("userId")

    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "title is required"}), 422
    title = title.strip()
    if len(title) > TITLE_MAX_LEN:
        return jsonify({"error": f"title length must be <= {TITLE_MAX_LEN}"}), 422

    if not isinstance(body, str) or not body.strip():
        return jsonify({"error": "body is required"}), 422
    body = body.strip()
    if len(body) > BODY_MAX_LEN:
        return jsonify({"error": f"body length must be <= {BODY_MAX_LEN}"}), 422

    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        return jsonify({"error": "userId must be a positive integer"}), 422

    if user_id != current_user_id:
        return jsonify({"error": "forbidden: userId does not match token user"}), 403

    db = get_db()
    idem_key = request.headers.get("Idempotency-Key")

    def find_by_idempotency_key():
        return db.execute(
            """
            SELECT p.id, p.user_id, p.title, p.body
            FROM idempotency_keys k
            JOIN posts p ON k.post_id = p.id
            WHERE k.key = ? AND k.user_id = ?
            """,
            (idem_key, current_user_id),
        ).fetchone()

    def post_response(row):
        return (
            jsonify(
                {
                    "id": row["id"],
                    "userId": row["user_id"],
                    "title": row["title"],
                    "body": row["body"],
                }
            ),
            201,
        )

    # BEGIN IMMEDIATE 立即获取写锁，让并发创建串行执行，
    # 避免多个请求同时通过「查 key / 查 title」检查
    db.execute("BEGIN IMMEDIATE")
    try:
        if idem_key:
            row = find_by_idempotency_key()
            if row is not None:
                db.rollback()
                return post_response(row)

        existing = db.execute(
            "SELECT id FROM posts WHERE user_id = ? AND title = ?",
            (current_user_id, title),
        ).fetchone()
        if existing is not None:
            db.rollback()
            return (
                jsonify(
                    {
                        "error": (
                            "conflict: post with same title "
                            "already exists for this user"
                        )
                    }
                ),
                409,
            )

        cursor = db.execute(
            "INSERT INTO posts (user_id, title, body) VALUES (?, ?, ?)",
            (current_user_id, title, body),
        )
        post_id = cursor.lastrowid

        if idem_key:
            db.execute(
                "INSERT INTO idempotency_keys (key, user_id, post_id) "
                "VALUES (?, ?, ?)",
                (idem_key, current_user_id, post_id),
            )

        db.commit()
    except sqlite3.IntegrityError:
        # 唯一约束兜底：回滚后回查，同 key 返回首次结果，否则 409
        db.rollback()
        if idem_key:
            row = find_by_idempotency_key()
            if row is not None:
                return post_response(row)
        return (
            jsonify(
                {
                    "error": (
                        "conflict: post with same title "
                        "already exists for this user"
                    )
                }
            ),
            409,
        )

    return (
        jsonify(
            {
                "id": post_id,
                "userId": current_user_id,
                "title": title,
                "body": body,
            }
        ),
        201,
    )


@app.route("/posts/<int:post_id>", methods=["GET"])
def get_post(post_id):
    current_user_id, error = require_auth()
    if error:
        return error

    row = get_db().execute(
        "SELECT id, user_id, title, body FROM posts WHERE id = ?",
        (post_id,),
    ).fetchone()

    if row is None:
        return jsonify({"error": "post not found"}), 404

    if row["user_id"] != current_user_id:
        return (
            jsonify({"error": "forbidden: cannot access other user's post"}),
            403,
        )

    return (
        jsonify(
            {
                "id": row["id"],
                "userId": row["user_id"],
                "title": row["title"],
                "body": row["body"],
            }
        ),
        200,
    )


@app.route("/posts", methods=["GET"])
def list_posts():
    current_user_id, error = require_auth()
    if error:
        return error

    user_id_str = request.args.get("userId")

    if user_id_str is not None:
        try:
            filter_user_id = int(user_id_str)
        except ValueError:
            return jsonify({"error": "userId must be an integer"}), 422

        if filter_user_id <= 0:
            return jsonify({"error": "userId must be positive"}), 422

        if filter_user_id != current_user_id:
            return (
                jsonify({"error": "forbidden: cannot query other user's posts"}),
                403,
            )

        target_user_id = filter_user_id
    else:
        target_user_id = current_user_id

    rows = get_db().execute(
        "SELECT id, user_id, title, body FROM posts WHERE user_id = ? ORDER BY id",
        (target_user_id,),
    ).fetchall()

    return (
        jsonify(
            [
                {
                    "id": row["id"],
                    "userId": row["user_id"],
                    "title": row["title"],
                    "body": row["body"],
                }
                for row in rows
            ]
        ),
        200,
    )

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/_reset", methods=["POST"])
def reset():
    db = get_db()
    db.execute("DELETE FROM posts")
    db.execute("DELETE FROM idempotency_keys")
    db.execute("DELETE FROM sqlite_sequence WHERE name='posts'")
    db.commit()
    return jsonify({"ok": True}), 200


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", "5000"))
    print(f"Mini service started at http://127.0.0.1:{port}", flush=True)
    app.run(host="127.0.0.1", port=port, debug=False)