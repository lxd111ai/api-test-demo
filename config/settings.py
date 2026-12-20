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