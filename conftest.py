import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from api.post_api import PostApi
from config.settings import get_base_url, get_timeout


@pytest.fixture(scope="session")
def post_api(session, base_url):
    return PostApi(session, base_url, timeout=get_timeout())

@pytest.fixture(scope="session")
def base_url():
    return get_base_url()


@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=0.5,
        status_forcelist=(500, 502, 503, 504),
        allowed_methods=frozenset(["GET", "HEAD", "OPTIONS"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    with s:
        yield s
