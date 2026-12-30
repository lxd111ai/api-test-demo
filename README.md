# API 自动化测试练习项目

基于 JSONPlaceholder 公开接口，使用 Python + requests + pytest 完成基础接口自动化练习。

## 技术栈
- Python 3
- requests
- pytest
- Git




## 项目结构

```text
api-test-demo/
├── .github/workflows/api-tests.yml   # GitHub Actions CI 配置
├── api/post_api.py                   # 接口请求封装
├── config/settings.py                # 环境变量与超时配置
├── utils/data_loader.py              # YAML 数据读取
├── utils/logger.py                   # 日志输出
├── data/posts.yaml                   # 测试数据
├── docs/                             # 测试文档
│   ├── test_design.md                # 接口测试用例设计
│   ├── sql_notes.md                  # SQL 测试笔记
│   ├── linux_notes.md                # Linux 测试笔记
│   ├── bug_report_template.md        # 缺陷单模板
│   ├── bug_report_example.md         # 缺陷单演练示例
│   └── test_report_example.md        # 测试报告示例
├── conftest.py                       # Session、base_url、post_api fixture
├── test_posts.py                     # 接口自动化测试用例
├── demo_requests.py                  # 最初的单接口练习脚本
├── sql_practice.py                   # SQL 练习脚本
├── pytest.ini                        # pytest 配置与自定义 marker
├── requirements.txt                  # 项目依赖
├── api-test-demo.postman_collection.json  # Postman 接口集合
└── README.md
├── mini_service/app.py              # 本地 Flask + SQLite mini 被测服务
├── test_mini_service.py             # 本地服务鉴权/校验/落库断言用例
## 环境配置
默认使用 JSONPlaceholder，可通过环境变量切换基础地址：
```powershell
$env:API_BASE_URL="https://your-test-env.example.com"
pytest -v
```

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

## 超时与重试
- 网络超时：用例失败/报错，提示环境或性能问题。

- 服务 5xx 且可重试：重试后仍失败则断言失败。

- 业务 4xx：不重试，直接断言状态码和错误体。

- POST 重复风险：不自动重试；若真实业务需要重试，应引入幂等键 Idempotency-Key，由业务保证重复请求不会重复创建。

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

```
## 本地 mini 被测服务（Flask + SQLite）

公开的 JSONPlaceholder 是 Mock 接口，不鉴权、不校验字段、不落库，因此 401/403/422、越权、幂等和数据库副作用此前只停留在用例设计中。为把这些规则落地为可执行自动化测试，项目内新增了本地 Flask + SQLite mini 被测服务。

### 服务能力与覆盖场景
- **401 未认证**：未携带或携带无效 `Authorization: Bearer <token>` 返回 401
- **403 越权**：
  - 创建时 Token 用户与请求体 `userId` 不一致返回 403
  - 查询单条时访问他人帖子返回 403
  - 按 `userId` 过滤查询他人数据返回 403
- **422 参数校验**：
  - 缺少 `title` / `body` / `userId` 返回 422
  - `title` 长度 > 100、`body` 长度 > 1000 返回 422
  - `userId` 传 `"abc"`、`-1`、`true`、`1.5` 等弱类型/非法值返回 422
- **404 / 201 / 200 主流程**：创建帖子、查询单条、列表查询、查询不存在资源返回 404
- **列表数据隔离**：不带 `userId` 查询列表时只返回当前 Token 用户的数据
- **409 重复冲突**：同一用户相同 `title` 重复创建返回 409，数据库只保留 1 条
- **幂等键 Idempotency-Key**：相同用户相同 key 重放返回首次创建结果，不新增记录
- **数据库落库断言**：创建成功后查询 SQLite `posts` 表，校验 `title`/`body`/`user_id` 真正持久化；参数错误时确认未写入
- **JSON Schema 契约校验**：对创建、单条查询、列表查询响应做结构、类型、必填字段校验
- **数据隔离**：测试通过 `/_reset` 在每个用例前清空 `posts` 与 `idempotency_keys`

### 测试账号（Token）
- `Authorization: Bearer test-token` → 用户 1
- `Authorization: Bearer user2-token` → 用户 2

### 启动服务
```powershell
python -m pip install -r requirements.txt
python mini_service/app.py
```
### 本地运行本地服务用例

本地跑 `local_service` 用例前，必须先启动 mini 服务（打开终端 1 保持运行）：

```powershell
python mini_service/app.py
``` 
### 启动服务
安装依赖（若未安装 Flask）：
```powershell
pip install flask

```
## 协作与质量门禁
- 功能开发使用 `feature` 分支，通过 Pull Request 合并到 `main`
- PR 自动触发 GitHub Actions 执行接口测试；检查通过后合并
- 合并到 `main` 后自动重新生成 Allure 报告并部署 GitHub Pages
- `local_service` 标记用例默认不进入 CI，需本地启动 mini 服务后单独执行