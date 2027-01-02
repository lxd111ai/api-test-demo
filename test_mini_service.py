import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import allure
import jsonschema
import pytest
import requests

from api.mini_post_api import MiniPostApi
from config.settings import (
    get_mini_base_url,
    get_mini_user1_token,
    get_mini_user2_token,
    get_timeout,
)

BASE_URL = get_mini_base_url()
DB_PATH = Path(
    os.getenv(
        "MINI_DB_PATH",
        Path(__file__).resolve().parent / "mini_service" / "posts.db",
    )
).resolve()

AUTH_HEADER = {"Authorization": f"Bearer {get_mini_user1_token()}"}    # 用户 1
USER2_HEADER = {"Authorization": f"Bearer {get_mini_user2_token()}"}  # 用户 2

POST_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "userId": {"type": "integer", "minimum": 1},
        "title": {"type": "string", "minLength": 1, "maxLength": 100},
        "body": {"type": "string", "minLength": 1, "maxLength": 1000},
    },
    "required": ["id", "userId", "title", "body"],
    "additionalProperties": False,
}

POST_LIST_SCHEMA = {
    "type": "array",
    "items": POST_SCHEMA,
}

ERROR_SCHEMA = {
    "type": "object",
    "properties": {"error": {"type": "string", "minLength": 1}},
    "required": ["error"],
    "additionalProperties": False,
}

pytestmark = [
    pytest.mark.nondestructive,
    pytest.mark.local_service,
    allure.feature("本地 mini 服务接口测试"),
]


@pytest.fixture(scope="session")
def mini_api(session):
    return MiniPostApi(session, BASE_URL, timeout=get_timeout())


@pytest.fixture(autouse=True)
def reset_data(mini_api):
    resp = mini_api.reset()
    assert resp.status_code == 200, "mini 服务未启动或重置失败"
    yield


def count_posts_in_db() -> int:
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0]


@allure.story("鉴权")
@allure.title("未带 Token 创建帖子返回 401")
def test_create_post_without_token_returns_401(mini_api):
    resp = mini_api.create_post({"title": "a", "body": "b", "userId": 1})
    assert resp.status_code == 401
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert resp.json()["error"] == "unauthorized"


@allure.story("参数校验")
@allure.title("缺少必填字段返回 422 且不落库")
@pytest.mark.parametrize(
    "payload, expected_keyword",
    [
        ({"body": "b", "userId": 1}, "title"),
        ({"title": "a", "userId": 1}, "body"),
        ({"title": "a", "body": "b"}, "userId"),
    ],
    ids=["missing-title", "missing-body", "missing-userId"],
)
def test_create_post_missing_required_field_returns_422(
    mini_api, payload, expected_keyword
):
    resp = mini_api.create_post(payload, headers=AUTH_HEADER)
    assert resp.status_code == 422
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert expected_keyword in resp.json()["error"]
    assert count_posts_in_db() == 0


@allure.story("边界场景")
@allure.title("title/body 合法边界长度创建成功")
@pytest.mark.parametrize(
    "title, body",
    [
        ("a", "b" * 1000),
        ("a" * 100, "b"),
    ],
    ids=["title-min-body-max", "title-max-body-min"],
)
def test_create_post_legal_boundary_lengths_returns_201(mini_api, title, body):
    resp = mini_api.create_post(
        {"title": title, "body": body, "userId": 1}, headers=AUTH_HEADER
    )
    assert resp.status_code == 201
    data = resp.json()
    jsonschema.validate(data, POST_SCHEMA)
    assert data["title"] == title
    assert data["body"] == body
    assert count_posts_in_db() == 1


@allure.story("参数校验")
@allure.title("title 为空、纯空格或非字符串返回 422 且不落库")
@pytest.mark.parametrize(
    "title",
    ["", "   ", 12345],
    ids=["empty-title", "blank-title", "numeric-title"],
)
def test_create_post_invalid_title_returns_422(mini_api, title):
    resp = mini_api.create_post(
        {"title": title, "body": "b", "userId": 1}, headers=AUTH_HEADER
    )
    assert resp.status_code == 422
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert "title" in resp.json()["error"]
    assert count_posts_in_db() == 0


@allure.story("越权")
@allure.title("Token 用户与 userId 不一致返回 403")
def test_create_post_cross_user_returns_403(mini_api):
    resp = mini_api.create_post(
        {"title": "a", "body": "b", "userId": 2}, headers=AUTH_HEADER
    )
    assert resp.status_code == 403
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("正常创建")
@allure.title("合法参数创建帖子返回 201 且落库正确")
def test_create_post_success_and_db_persisted(mini_api):
    payload = {"title": "hello", "body": "world", "userId": 1}
    resp = mini_api.create_post(payload, headers=AUTH_HEADER)
    assert resp.status_code == 201
    data = resp.json()
    jsonschema.validate(data, POST_SCHEMA)
    assert data["title"] == payload["title"]
    assert data["body"] == payload["body"]
    assert data["userId"] == 1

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
def test_get_nonexistent_post_returns_404(mini_api):
    resp = mini_api.get_post(999999, headers=AUTH_HEADER)
    assert resp.status_code == 404
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert resp.json()["error"] == "post not found"


@allure.story("查询与过滤")
@allure.title("按 userId 过滤返回当前用户帖子列表")
def test_filter_posts_by_user(mini_api):
    for title in ["post-1", "post-2"]:
        mini_api.create_post(
            {"title": title, "body": "body", "userId": 1}, headers=AUTH_HEADER
        )

    resp = mini_api.list_posts(headers=AUTH_HEADER, params={"userId": 1})
    assert resp.status_code == 200
    data = resp.json()
    jsonschema.validate(data, POST_LIST_SCHEMA)
    assert isinstance(data, list)
    assert len(data) == 2
    assert all(item["userId"] == 1 for item in data)


@allure.story("鉴权")
@allure.title("未带 Token 查询单条帖子返回 401")
def test_get_post_without_token_returns_401(mini_api):
    resp = mini_api.get_post(1)
    assert resp.status_code == 401
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert resp.json()["error"] == "unauthorized"


@allure.story("越权")
@allure.title("按 userId 查询别人帖子返回 403")
def test_filter_other_user_posts_returns_403(mini_api):
    resp = mini_api.list_posts(headers=AUTH_HEADER, params={"userId": 2})
    assert resp.status_code == 403
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("越权读取")
@allure.title("用户2不能读取用户1的单条帖子，返回 403")
def test_user2_cannot_read_user1_post(mini_api):
    resp = mini_api.create_post(
        {"title": "user1-private", "body": "secret", "userId": 1},
        headers=AUTH_HEADER,
    )
    assert resp.status_code == 201
    post_id = resp.json()["id"]

    resp = mini_api.get_post(post_id, headers=USER2_HEADER)
    assert resp.status_code == 403
    jsonschema.validate(resp.json(), ERROR_SCHEMA)
    assert "forbidden" in resp.json()["error"].lower()


@allure.story("越权列表")
@allure.title("用户2不带 userId 查询列表时，不应看到用户1的数据")
def test_list_posts_only_returns_current_user_data(mini_api):
    mini_api.create_post(
        {"title": "user1-post", "body": "b1", "userId": 1}, headers=AUTH_HEADER
    )
    mini_api.create_post(
        {"title": "user2-post", "body": "b2", "userId": 2}, headers=USER2_HEADER
    )

    resp = mini_api.list_posts(headers=USER2_HEADER)
    assert resp.status_code == 200
    data = resp.json()
    jsonschema.validate(data, POST_LIST_SCHEMA)
    assert isinstance(data, list)
    assert all(item["userId"] == 2 for item in data)
    assert all(item["title"] != "user1-post" for item in data)


@allure.story("重复提交")
@allure.title("同一用户相同 title 重复创建返回 409 且数据库只有一条")
def test_duplicate_title_returns_409_and_db_has_one_row(mini_api):
    payload = {"title": "dup-title", "body": "body-1", "userId": 1}

    resp1 = mini_api.create_post(payload, headers=AUTH_HEADER)
    assert resp1.status_code == 201

    resp2 = mini_api.create_post(payload, headers=AUTH_HEADER)
    assert resp2.status_code == 409
    jsonschema.validate(resp2.json(), ERROR_SCHEMA)
    assert "conflict" in resp2.json()["error"].lower()

    assert count_posts_in_db() == 1


@allure.story("幂等性")
@allure.title("相同 Idempotency-Key 重放返回首次结果且不新增记录")
def test_idempotency_key_replay_returns_same_post_without_duplicate_row(mini_api):
    headers = {**AUTH_HEADER, "Idempotency-Key": "idem-001"}
    payload = {"title": "idem-title", "body": "idem-body", "userId": 1}

    resp1 = mini_api.create_post(payload, headers=headers)
    assert resp1.status_code == 201
    data1 = resp1.json()
    jsonschema.validate(data1, POST_SCHEMA)

    resp2 = mini_api.create_post(payload, headers=headers)
    assert resp2.status_code == 201
    data2 = resp2.json()
    jsonschema.validate(data2, POST_SCHEMA)

    assert data2["id"] == data1["id"]
    assert data2["title"] == data1["title"]
    assert count_posts_in_db() == 1


@allure.story("边界与弱类型")
@allure.title("字段超长或 userId 弱类型返回 422 且不落库")
@pytest.mark.parametrize(
    "title, body, user_id, expected_keyword",
    [
        ("a" * 101, "body", 1, "title"),
        ("ok", "b" * 1001, 1, "body"),
        ("ok", "body", "abc", "userId"),
        ("ok", "body", -1, "userId"),
        ("ok", "body", True, "userId"),
        ("ok", "body", 1.5, "userId"),
    ],
)
def test_boundary_and_weak_type_validation_returns_422(
    mini_api, title, body, user_id, expected_keyword
):
    resp = mini_api.create_post(
        {"title": title, "body": body, "userId": user_id}, headers=AUTH_HEADER
    )
    assert resp.status_code == 422
    body_json = resp.json()
    jsonschema.validate(body_json, ERROR_SCHEMA)
    assert expected_keyword.lower() in body_json["error"].lower()
    assert count_posts_in_db() == 0


@allure.story("响应契约")
@allure.title("创建、单条查询与列表响应符合 JSON Schema")
def test_response_payload_matches_json_schema(mini_api):
    payload = {"title": "schema-check", "body": "schema-body", "userId": 1}

    resp = mini_api.create_post(payload, headers=AUTH_HEADER)
    assert resp.status_code == 201
    created = resp.json()
    jsonschema.validate(created, POST_SCHEMA)
    post_id = created["id"]

    resp = mini_api.get_post(post_id, headers=AUTH_HEADER)
    assert resp.status_code == 200
    jsonschema.validate(resp.json(), POST_SCHEMA)

    resp = mini_api.list_posts(headers=AUTH_HEADER)
    assert resp.status_code == 200
    jsonschema.validate(resp.json(), POST_LIST_SCHEMA)


@allure.story("健康检查")
@allure.title("GET /health 返回 200 且状态为 ok")
def test_health_check_returns_ok(mini_api):
    resp = mini_api.session.get(f"{BASE_URL}/health", timeout=5)
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}



def _concurrent_create(payload, headers_list):
    """用屏障让所有线程同时发出创建请求，返回响应列表。"""
    barrier = Barrier(len(headers_list))

    def create_once(headers):
        with requests.Session() as session:
            session.trust_env = False
            api = MiniPostApi(session, BASE_URL, timeout=get_timeout())
            barrier.wait(timeout=10)
            return api.create_post(payload, headers=headers)

    with ThreadPoolExecutor(max_workers=len(headers_list)) as executor:
        return list(executor.map(create_once, headers_list))


@allure.story("并发幂等")
@allure.title("相同 Idempotency-Key 并发 10 次只创建一条")
def test_concurrent_same_idempotency_key_creates_one_post(mini_api):
    payload = {"title": "concurrent-idem", "body": "body", "userId": 1}
    headers = {**AUTH_HEADER, "Idempotency-Key": "idem-concurrent-001"}

    responses = _concurrent_create(payload, [headers] * 10)
    statuses = [resp.status_code for resp in responses]

    assert statuses == [201] * 10, f"实际状态码: {statuses}"
    ids = {resp.json()["id"] for resp in responses}
    assert len(ids) == 1, f"返回了多个 id: {ids}"
    assert count_posts_in_db() == 1


@allure.story("并发冲突")
@allure.title("相同 title 不同 key 并发 10 次只有一个成功")
def test_concurrent_same_title_only_one_succeeds(mini_api):
    payload = {"title": "concurrent-dup", "body": "body", "userId": 1}
    headers_list = [
        {**AUTH_HEADER, "Idempotency-Key": f"idem-concurrent-{i}"}
        for i in range(10)
    ]

    responses = _concurrent_create(payload, headers_list)
    statuses = sorted(resp.status_code for resp in responses)

    assert statuses == [201] + [409] * 9, f"实际状态码: {statuses}"
    assert count_posts_in_db() == 1