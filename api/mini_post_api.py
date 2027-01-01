import allure

from utils.logger import get_logger

logger = get_logger()


class MiniPostApi:
    """本地 mini 被测服务的接口封装，风格与 PostApi 保持一致。"""

    def __init__(self, session, base_url, timeout=(3, 10)):
        self.session = session
        self.base_url = base_url
        self.timeout = timeout

    def create_post(self, payload, headers=None):
        with allure.step("POST /posts（本地服务）"):
            resp = self.session.post(
                f"{self.base_url}/posts",
                json=payload,
                headers=headers,
                timeout=self.timeout,
            )
        logger.info("POST /posts -> %s", resp.status_code)
        return resp

    def get_post(self, post_id, headers=None):
        with allure.step(f"GET /posts/{post_id}（本地服务）"):
            resp = self.session.get(
                f"{self.base_url}/posts/{post_id}",
                headers=headers,
                timeout=self.timeout,
            )
        logger.info("GET /posts/%s -> %s", post_id, resp.status_code)
        return resp

    def list_posts(self, headers=None, params=None):
        with allure.step("GET /posts（本地服务）"):
            resp = self.session.get(
                f"{self.base_url}/posts",
                headers=headers,
                params=params,
                timeout=self.timeout,
            )
        logger.info("GET /posts -> %s", resp.status_code)
        return resp

    def reset(self):
        with allure.step("POST /_reset（本地服务）"):
            resp = self.session.post(
                f"{self.base_url}/_reset",
                timeout=self.timeout,
            )
        logger.info("POST /_reset -> %s", resp.status_code)
        return resp