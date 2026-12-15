import pytest
import requests

BASE_URL = "https://jsonplaceholder.typicode.com"


@pytest.fixture(scope="session")
def base_url():
    """整个测试会话共用同一个基础地址"""
    return BASE_URL


@pytest.fixture(scope="session")
def session():
    """复用 HTTP 连接，测试结束后自动关闭"""
    with requests.Session() as s:
        yield s