import pytest

pytestmark = pytest.mark.nondestructive
# 1. 查询列表
def test_get_posts_list(session, base_url):
    resp = session.get(f"{base_url}/posts")
    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, list), f"期望返回列表，实际是 {type(data)}"
    assert len(data) > 0

    first = data[0]
    assert "id" in first
    assert "title" in first
    assert "userId" in first


# 2. 查询单条
def test_get_single_post(session, base_url):
    resp = session.get(f"{base_url}/posts/1")
    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, dict)
    assert data["id"] == 1
    assert "title" in data


# 3. 新增
def test_create_post(session, base_url):
    payload = {
        "title": "study pytest",
        "body": "practice api automation",
        "userId": 1
    }
    resp = session.post(f"{base_url}/posts", json=payload)
    assert resp.status_code == 201

    data = resp.json()
    assert "id" in data
    assert data["title"] == payload["title"]
    assert data["body"] == payload["body"]


# 4. 修改
def test_update_post(session, base_url):
    payload = {
        "id": 1,
        "title": "updated title",
        "body": "updated body",
        "userId": 1
    }
    resp = session.put(f"{base_url}/posts/1", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    assert data["title"] == "updated title"


# 5. 删除
def test_delete_post(session, base_url):
    resp = session.delete(f"{base_url}/posts/1")
    assert resp.status_code == 200

    # jsonplaceholder 的 DELETE 会返回空对象 {}
    data = resp.json()
    assert isinstance(data, dict)
    assert data == {}


# 6. 参数化：一次测多个 id
@pytest.mark.parametrize("post_id", [1, 2, 3])
def test_get_multiple_posts(session, base_url, post_id):
    resp = session.get(f"{base_url}/posts/{post_id}")
    assert resp.status_code == 200

    data = resp.json()
    assert data["id"] == post_id
    assert "title" in data


# 7. 异常场景：查询不存在的资源，应返回 404
def test_get_nonexistent_post(session, base_url):
    resp = session.get(f"{base_url}/posts/999999")
    assert resp.status_code == 404

    data = resp.json()
    assert isinstance(data, dict)
    assert data == {}


# 8. 边界/异常：POST 空对象，观察 mock 接口行为
def test_create_post_with_empty_body(session, base_url):
    resp = session.post(f"{base_url}/posts", json={})
    assert resp.status_code == 201  # JSONPlaceholder 不校验字段，仍返回 201

    data = resp.json()
    assert "id" in data
    # 说明：真实业务接口这里应返回 400/422，并校验必填字段；
    # JSONPlaceholder 是模拟接口，不提供字段校验，因此记录其实际行为。
    assert "title" not in data


# 9. 查询参数过滤：按 userId 查询，返回列表内字段应符合条件
@pytest.mark.parametrize("user_id", [1, 2])
def test_filter_posts_by_user(session, base_url, user_id):
    resp = session.get(f"{base_url}/posts", params={"userId": user_id})
    assert resp.status_code == 200

    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all(item["userId"] == user_id for item in data)