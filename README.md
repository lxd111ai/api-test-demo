# API 自动化测试练习项目

基于 JSONPlaceholder 公开接口，使用 Python + requests + pytest 完成基础接口自动化练习。

## 技术栈
- Python 3
- requests
- pytest
- Git

## 项目结构
- `conftest.py`：Base URL 与 Session fixture
- `test_posts.py`：接口测试用例
- `demo_requests.py`：最初的单接口练习脚本
- `api/post_api.py`：接口请求封装
- `utils/data_loader.py`：YAML 数据读取
- `utils/logger.py`：日志输出
- `conftest.py`：Session、base_url、post_api fixture
- `test_posts.py`：测试用例
- `data/posts.yaml`：测试数据

## 覆盖内容
- GET 列表 / 单条查询
- POST 新增
- PUT 修改
- DELETE 删除
- 状态码断言
- 返回类型与关键字段断言
- `pytest.mark.parametrize` 参数化
- 异常场景：不存在资源返回 404
- 查询参数过滤：按 userId 过滤并校验列表字段
- 边界观察：空请求体在 mock 接口下的实际行为及与真实业务的差异

## 在线测试报告
- Allure 报告：https://lxd111ai.github.io/api-test-demo/
- 每次 push 到 main 分支后，由 GitHub Actions 自动运行测试并更新报告。

## 持续集成
- 使用 GitHub Actions 在 Ubuntu 环境自动安装依赖并执行 pytest
- 自动生成 Allure HTML 报告并部署到 GitHub Pages

![API Tests](https://github.com/lxd111ai/api-test-demo/actions/workflows/api-tests.yml/badge.svg)

## 运行方式
```bash
pip install -r requirements.txt
pytest -vs
