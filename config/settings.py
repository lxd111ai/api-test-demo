import os

DEFAULT_BASE_URL = "https://jsonplaceholder.typicode.com"
DEFAULT_TIMEOUT = (3, 10)


def get_timeout() -> tuple[int, int]:
    """返回 (连接超时, 读取超时)，单位秒"""
    connect = int(os.getenv("API_CONNECT_TIMEOUT", "3"))
    read = int(os.getenv("API_READ_TIMEOUT", "10"))
    return connect, read

def get_base_url() -> str:
    """优先读取环境变量 API_BASE_URL，否则使用默认地址"""
    return os.getenv("API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


DEFAULT_MINI_BASE_URL = "http://127.0.0.1:5000"


def get_mini_base_url() -> str:
    """本地 mini 服务基础地址，优先读取环境变量 MINI_BASE_URL"""
    return os.getenv("MINI_BASE_URL", DEFAULT_MINI_BASE_URL).rstrip("/")


def get_mini_user1_token() -> str:
    """本地 mini 服务用户 1 的 token，优先读取环境变量 MINI_USER1_TOKEN"""
    return os.getenv("MINI_USER1_TOKEN", "test-token")


def get_mini_user2_token() -> str:
    """本地 mini 服务用户 2 的 token，优先读取环境变量 MINI_USER2_TOKEN"""
    return os.getenv("MINI_USER2_TOKEN", "user2-token")