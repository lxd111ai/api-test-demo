import allure
import pytest

from utils.data_loader import load_yaml

POSTS_DATA = load_yaml("posts.yaml")

pytestmark = [
    pytest.mark.nondestructive,
    allure.feature("公开 Mock 接口观察（JSONPlaceholder，不持久化）"),
]


@allure.story("正常查询")
@allure.title("GET /posts 返回列表且字段完整")
def test_get_posts_list(post_api):
    with allure.step("发送 GET /posts 请求"):
        resp = post_api.get_posts()

    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, list), f"期望返回列表，实际是 {type(data)}"
    assert len(data) > 0

    first = data[0]
    assert "id" in first
    assert "title" in first
    assert "userId" in first


@allure.story("正常查询")
@allure.title("GET /posts/1 返回单条帖子")
def test_get_single_post(post_api):
    with allure.step("发送 GET /posts/1 请求"):
        resp = post_api.get_post(1)

    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, dict)
    assert data["id"] == 1
    assert "title" in data


@allure.story("新增")
@allure.title("POST /posts 创建帖子成功（YAML 数据驱动）")
@pytest.mark.parametrize("payload", POSTS_DATA["create_posts"])
def test_create_post(post_api, payload):
    with allure.step("发送 POST /posts 请求"):
        resp = post_api.create_post(payload)

    assert resp.status_code == 201

    data = resp.json()
    assert "id" in data
    assert data["title"] == payload["title"]
    assert data["body"] == payload["body"]


@allure.story("修改")
@allure.title("PUT /posts/1 修改帖子成功（YAML 数据驱动）")
def test_update_post(post_api):
    payload = POSTS_DATA["update_post"]

    with allure.step("发送 PUT /posts/1 请求"):
        resp = post_api.update_post(payload["id"], payload)

    assert resp.status_code == 200

    data = resp.json()
    assert data["title"] == payload["title"]


@allure.story("删除")
@allure.title("DELETE /posts/1 删除帖子成功")
def test_delete_post(post_api):
    with allure.step("发送 DELETE /posts/1 请求"):
        resp = post_api.delete_post(1)

    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, dict)
    assert data == {}


@allure.story("参数化查询")
@allure.title("GET /posts/{post_id} 多 ID 参数化查询")
@pytest.mark.parametrize("post_id", [1, 2, 3])
def test_get_multiple_posts(post_api, post_id):
    with allure.step(f"发送 GET /posts/{post_id} 请求"):
        resp = post_api.get_post(post_id)

    assert resp.status_code == 200

    data = resp.json()
    assert data["id"] == post_id
    assert "title" in data


@allure.story("异常场景")
@allure.title("GET 不存在的帖子返回 404")
def test_get_nonexistent_post(post_api):
    with allure.step("发送不存在资源请求"):
        resp = post_api.get_post(999999)
        allure.attach(
            f"URL: {resp.url}\nStatus: {resp.status_code}\nBody: {resp.text}",
            name="请求与响应详情",
            attachment_type=allure.attachment_type.TEXT,
        )

    assert resp.status_code == 404

    data = resp.json()
    assert isinstance(data, dict)
    assert data == {}


@allure.story("边界场景")
@allure.title("POST 空请求体的实际行为")
def test_create_post_with_empty_body(post_api):
    with allure.step("发送空 JSON body"):
        resp = post_api.create_post({})

    assert resp.status_code == 201

    data = resp.json()
    assert "id" in data
    assert "title" not in data


@allure.story("查询参数过滤")
@allure.title("GET /posts?userId={user_id} 按用户过滤")
@pytest.mark.parametrize("user_id", POSTS_DATA["filter_users"])
def test_filter_posts_by_user(post_api, user_id):
    with allure.step(f"发送 userId={user_id} 查询请求"):
        resp = post_api.filter_posts_by_user(user_id)

    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all(item["userId"] == user_id for item in data)