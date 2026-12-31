import sqlite3


def print_rows(title, rows):
    print(f"\n=== {title} ===")
    if not rows:
        print("(无数据)")
        return
    for row in rows:
        print(dict(row))


def main():
    # 使用内存数据库，每次运行都是干净环境，不产生本地 .db 文件
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row  # 让结果可以按列名取值
    cursor = conn.cursor()

    # 1. 建表
    cursor.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE
        );

        CREATE TABLE posts (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            title TEXT NOT NULL,
            status TEXT DEFAULT 'published'
        );
    """)

    # 2. 插入测试数据（故意让用户 3 没有文章，方便测试 LEFT JOIN 查脏数据）
    users = [
        (1, "张三", "zhangsan@example.com"),
        (2, "李四", "lisi@example.com"),
        (3, "王五", "wangwu@example.com"),
    ]
    posts = [
        (1, 1, "pytest 入门", "published"),
        (2, 1, "requests 实战", "published"),
        (3, 2, "接口断言技巧", "draft"),
        (4, 2, "Allure 报告", "published"),
        (5, 1, "YAML 数据驱动", "draft"),
    ]

    cursor.executemany(
        "INSERT INTO users (id, name, email) VALUES (?, ?, ?)", users
    )
    cursor.executemany(
        "INSERT INTO posts (id, user_id, title, status) VALUES (?, ?, ?, ?)",
        posts,
    )
    conn.commit()

    # 3. 查询所有文章
    cursor.execute("SELECT * FROM posts ORDER BY id")
    print_rows("查询所有文章", cursor.fetchall())

    # 4. 按 user_id 查询
    cursor.execute("SELECT * FROM posts WHERE user_id = ?", (1,))
    print_rows("查询 user_id=1 的文章", cursor.fetchall())

    # 5. JOIN：查询文章及作者名
    cursor.execute("""
        SELECT p.id, p.title, p.status, u.name AS author
        FROM posts p
        JOIN users u ON p.user_id = u.id
        ORDER BY p.id
    """)
    print_rows("JOIN 查询文章及作者名", cursor.fetchall())

    # 6. GROUP BY：统计每个用户的文章数量（包含 0 篇的用户）
    cursor.execute("""
        SELECT u.id, u.name, COUNT(p.id) AS post_count
        FROM users u
        LEFT JOIN posts p ON u.id = p.user_id
        GROUP BY u.id, u.name
        ORDER BY u.id
    """)
    print_rows("统计每个用户的文章数", cursor.fetchall())

    # 7. 测试常用：查“没有文章的用户”（LEFT JOIN + IS NULL）
    cursor.execute("""
        SELECT u.id, u.name
        FROM users u
        LEFT JOIN posts p ON u.id = p.user_id
        WHERE p.id IS NULL
    """)
    print_rows("没有文章的用户", cursor.fetchall())

    # 8. LIKE 模糊查询 + 状态过滤
    cursor.execute("""
        SELECT id, title, status
        FROM posts
        WHERE title LIKE ? AND status = ?
    """, ("%pytest%", "published"))
    print_rows("标题包含 pytest 且已发布的文章", cursor.fetchall())

    # 9. UPDATE 修改后验证
    cursor.execute(
        "UPDATE posts SET title = ? WHERE id = ?",
        ("pytest 入门（已更新）", 1),
    )
    conn.commit()
    cursor.execute("SELECT id, title FROM posts WHERE id = 1")
    print_rows("UPDATE 后查询 id=1", cursor.fetchall())

    # 10. DELETE 删除后验证
    cursor.execute("DELETE FROM posts WHERE id = ?", (5,))
    conn.commit()
    cursor.execute("SELECT * FROM posts WHERE id = 5")
    print_rows("DELETE 后查询 id=5（应为空）", cursor.fetchall())

    conn.close()


if __name__ == "__main__":
    main()