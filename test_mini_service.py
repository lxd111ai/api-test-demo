import os
import sqlite3
from pathlib import Path

import allure
import pytest
import requests

BASE_URL = "http://127.0.0.1:5000"
DB_PATH = Path(
    os.getenv(
        "MINI_DB_PATH",
        Path(__file__).parent / "mini_service" / "posts.db",
    )
)

AUTH_HEADER = {"Authorization": "Bearer test-token"}   # 用户 1
USER2_HEADER = {"Authorization": "Bearer user2-token"} # 用户 2

pytestmark = [
    pytest.mark.nondestructive,
    pytest.mark.local_service,
    allure.feature("本地 mini 服务接口测试"),
]

@pytest.fixture(autouse=True)
def reset_data():
    """每个用例前清空 posts 表，保证数据隔离"""
    resp = requests.post(f"{BASE_URL}/_reset", timeout=5)
    assert resp.status_code == 200, "mini 服务未启动或重置失败"
    yield


@allure.story("鉴权")
@allure.title("未带 Token 创建帖子返回 401")
def test_create_post_without_token_returns_401():
    resp = requests.post(
        f"{BASE_URL}/posts",
        json={"title": "a", "body": "b", "userId": 1},
        timeout=5,
    )
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthorized"


@allure.story("参数校验")
@allure.title("缺少 title 返回 422")
def test_create_post_missing_title_returns_422():
    resp = requests.post(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        json={"body": "b", "userId": 1},
        timeout=5,
    )
    assert resp.status_code == 422
    assert "title" in resp.json()["error"]


@allure.story("越权")
@allure.title("Token 用户与 userId 不一致返回 403")
def test_create_post_cross_user_returns_403():
    resp = requests.post(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        json={"title": "a", "body": "b", "userId": 2},
        timeout=5,
    )
    assert resp.status_code == 403
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("正常创建")
@allure.title("合法参数创建帖子返回 201 且落库正确")
def test_create_post_success_and_db_persisted():
    payload = {"title": "hello", "body": "world", "userId": 1}
    resp = requests.post(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        json=payload,
        timeout=5,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == payload["title"]
    assert data["body"] == payload["body"]
    assert data["userId"] == 1

    # 数据库断言：确认真的写入 SQLite
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT title, body, user_id FROM posts WHERE id = ?",
            (data["id"],),
        ).fetchone()

    assert row is not None
    assert row["title"] == payload["title"]
    assert row["body"] == payload["body"]
    assert row["user_id"] == 1


@allure.story("异常场景")
@allure.title("查询不存在帖子返回 404")
def test_get_nonexistent_post_returns_404():
    resp = requests.get(
        f"{BASE_URL}/posts/999999",
        headers=AUTH_HEADER,
        timeout=5,
    )
    assert resp.status_code == 404
    assert resp.json()["error"] == "post not found"


@allure.story("查询与过滤")
@allure.title("按 userId 过滤返回当前用户帖子列表")
def test_filter_posts_by_user():
    for title in ["post-1", "post-2"]:
        requests.post(
            f"{BASE_URL}/posts",
            headers=AUTH_HEADER,
            json={"title": title, "body": "body", "userId": 1},
            timeout=5,
        )

    resp = requests.get(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        params={"userId": 1},
        timeout=5,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert all(item["userId"] == 1 for item in data)


@allure.story("鉴权")
@allure.title("未带 Token 查询单条帖子返回 401")
def test_get_post_without_token_returns_401():
    resp = requests.get(f"{BASE_URL}/posts/1", timeout=5)
    assert resp.status_code == 401
    assert resp.json()["error"] == "unauthorized"


@allure.story("越权")
@allure.title("按 userId 查询别人帖子返回 403")
def test_filter_other_user_posts_returns_403():
    resp = requests.get(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        params={"userId": 2},
        timeout=5,
    )
    assert resp.status_code == 403
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("越权读取")
@allure.title("用户2不能读取用户1的单条帖子，返回 403")
def test_user2_cannot_read_user1_post():
    # 用户1先创建一条帖子
    resp = requests.post(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        json={"title": "user1-private", "body": "secret", "userId": 1},
        timeout=5,
    )
    assert resp.status_code == 201
    post_id = resp.json()["id"]

    # 用户2尝试读取该帖
    resp = requests.get(
        f"{BASE_URL}/posts/{post_id}",
        headers=USER2_HEADER,
        timeout=5,
    )
    assert resp.status_code == 403
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("越权列表")
@allure.title("用户2不带 userId 查询列表时，不应看到用户1的数据")
def test_list_posts_only_returns_current_user_data():
    # 用户1、用户2各建一条
    requests.post(
        f"{BASE_URL}/posts",
        headers=AUTH_HEADER,
        json={"title": "user1-post", "body": "b1", "userId": 1},
        timeout=5,
    )
    requests.post(
        f"{BASE_URL}/posts",
        headers=USER2_HEADER,
        json={"title": "user2-post", "body": "b2", "userId": 2},
        timeout=5,
    )

    # 用户2不带 userId 查列表
    resp = requests.get(f"{BASE_URL}/posts", headers=USER2_HEADER, timeout=5)
    assert resp.status_code == 200
    data = resp.json()

    assert isinstance(data, list)
    assert all(item["userId"] == 2 for item in data)
    assert all(item["title"] != "user1-post" for item in data)