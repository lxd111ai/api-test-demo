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

## 覆盖内容
- GET 列表 / 单条查询
- POST 新增
- PUT 修改
- DELETE 删除
- 状态码断言
- 返回类型与关键字段断言
- `pytest.mark.parametrize` 参数化

## 运行方式
```bash
pip install -r requirements.txt
pytest -vs