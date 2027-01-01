import allure

from utils.logger import get_logger

logger = get_logger()


class PostApi:
    def __init__(self, session, base_url, timeout=(3, 10)):
        self.session = session
        self.base_url = base_url
        self.timeout = timeout

    def get_posts(self):
        with allure.step("GET /posts"):
            resp = self.session.get(f"{self.base_url}/posts", timeout=self.timeout)
        logger.info("GET /posts -> %s", resp.status_code)
        return resp

    def get_post(self, post_id):
        with allure.step(f"GET /posts/{post_id}"):
            resp = self.session.get(
                f"{self.base_url}/posts/{post_id}", timeout=self.timeout
            )
        logger.info("GET /posts/%s -> %s", post_id, resp.status_code)
        return resp

    def create_post(self, payload):
        with allure.step("POST /posts"):
            resp = self.session.post(
                f"{self.base_url}/posts", json=payload, timeout=self.timeout
            )
        logger.info("POST /posts -> %s", resp.status_code)
        return resp

    def update_post(self, post_id, payload):
        with allure.step(f"PUT /posts/{post_id}"):
            resp = self.session.put(
                f"{self.base_url}/posts/{post_id}",
                json=payload,
                timeout=self.timeout,
            )
        logger.info("PUT /posts/%s -> %s", post_id, resp.status_code)
        return resp

    def delete_post(self, post_id):
        with allure.step(f"DELETE /posts/{post_id}"):
            resp = self.session.delete(
                f"{self.base_url}/posts/{post_id}", timeout=self.timeout
            )
        logger.info("DELETE /posts/%s -> %s", post_id, resp.status_code)
        return resp

    def filter_posts_by_user(self, user_id):
        with allure.step(f"GET /posts?userId={user_id}"):
            resp = self.session.get(
                f"{self.base_url}/posts",
                params={"userId": user_id},
                timeout=self.timeout,
            )
        logger.info("GET /posts?userId=%s -> %s", user_id, resp.status_code)
        return resp