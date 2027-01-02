# API 自动化测试练习项目

基于 JSONPlaceholder 公开接口与本地 Flask + SQLite mini 被测服务，使用 Python + requests + pytest 完成接口自动化测试练习。公开 Mock 接口用例 13 条，本地服务业务规则用例 29 条，合计 42 条。

## 技术栈

- Python 3
- requests + pytest：接口请求与自动化测试框架
- Flask + SQLite：本地 mini 被测服务
- PyYAML：测试数据驱动
- jsonschema：响应契约校验
- Allure：测试报告
- GitHub Actions：持续集成
- Postman：接口集合调试

## 项目结构

```text
api-test-demo/
├── .github/workflows/api-tests.yml   # GitHub Actions CI 配置
├── api/post_api.py                   # 公开接口请求封装
├── config/settings.py                # 环境变量与超时配置
├── utils/data_loader.py              # YAML 数据读取
├── utils/logger.py                   # 日志输出
├── data/posts.yaml                   # 测试数据
├── docs/                             # 测试文档
│   ├── test_design.md                # 接口测试用例设计
│   ├── sql_notes.md                  # SQL 测试笔记
│   ├── linux_notes.md                # Linux 测试笔记
│   ├── bug_report_template.md        # 缺陷单模板
│   ├── test_report_template.md       # 测试报告模板
│   └── test_report_example.md        # 测试报告示例
├── mini_service/app.py               # 本地 Flask + SQLite mini 被测服务
├── conftest.py                       # Session、base_url、post_api fixture
├── test_posts.py                     # 公开 Mock 接口用例（13 条）
├── test_mini_service.py              # 本地服务业务规则用例（29 条）
├── examples/                         # 练习脚本
│   ├── demo_requests.py              # 最初的单接口练习脚本
│   └── sql_practice.py               # SQL 练习脚本
├── api-test-demo.postman_collection.json  # Postman 接口集合
├── pytest.ini                        # pytest 配置与自定义 marker
├── requirements.txt                  # 项目依赖
├── requirements-dev.txt              # 开发依赖（ruff 等）
├── pyproject.toml                    # ruff 配置
└── README.md
```

## 环境配置与运行

### 安装依赖

```bash
python -m pip install -r requirements-dev.txt
```

### 公开 Mock 接口用例（13 条）

默认请求 JSONPlaceholder 公开接口，可直接运行：

```bash
python -m pytest test_posts.py -v
```

如需切换被测环境地址，设置环境变量 `API_BASE_URL` 后再运行（PowerShell 示例）：

```powershell
$env:API_BASE_URL = "https://your-test-env.example.com"
python -m pytest test_posts.py -v
```

### 本地 mini 服务用例（29 条）

先在一个终端启动本地被测服务，并保持运行：

```bash
python mini_service/app.py
```

再在另一个终端运行本地用例：

```bash
python -m pytest test_mini_service.py -o addopts="" -m local_service -v
```

说明：`pytest.ini` 默认排除了 `local_service` 标记的用例（避免没启动本地服务时误报失败），所以运行本地用例时需要用 `-o addopts=""` 覆盖默认配置，并用 `-m local_service` 指定标记。

如果用例在重置数据时返回 404，先检查 5000 端口是否被其他进程占用，而不是先怀疑用例代码。

### 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | 公开接口用例的基础地址 |
| `API_CONNECT_TIMEOUT` | `3` | 连接超时（秒） |
| `API_READ_TIMEOUT` | `10` | 读取超时（秒） |
| `PORT` | `5000` | 本地 mini 服务监听端口 |
| `MINI_DB_PATH` | `mini_service/posts.db` | 本地 mini 服务 SQLite 数据库路径 |
| `MINI_BASE_URL` | `http://127.0.0.1:5000` | 本地 mini 服务基础地址 |
| `MINI_USER1_TOKEN` | `test-token` | 本地 mini 服务用户 1 的 token |
| `MINI_USER2_TOKEN` | `user2-token` | 本地 mini 服务用户 2 的 token |

## 覆盖内容

公开 Mock 接口用例（`test_posts.py`，13 条）：

- GET 列表 / 单条查询、POST 新增、PUT 修改、DELETE 删除
- 状态码断言、返回类型与关键字段断言
- `pytest.mark.parametrize` 参数化与 YAML 数据驱动
- 异常场景：不存在资源返回 404
- 查询参数过滤：按 `userId` 过滤并校验列表字段
- 边界观察：空请求体在 Mock 接口下的实际行为，及与真实业务的差异

本地 mini 服务用例（`test_mini_service.py`，29 条）见下文「本地 mini 被测服务」。

说明：JSONPlaceholder 写操作不持久化，公开接口用例用于验证请求构造、HTTP 方法、状态码与返回结构，不能据此证明真实新增/修改/删除成功；真实业务规则以本地 mini 服务用例为准。

## 超时与重试

- 网络超时：用例失败/报错，提示环境或性能问题
- 服务 5xx 且方法可重试：重试后仍失败则断言失败
- 业务 4xx：不重试，直接断言状态码和错误体
- POST 重复风险：不自动重试；若真实业务需要重试，应引入幂等键 `Idempotency-Key`，由业务保证重复请求不会重复创建
- 当前重试策略只对 GET、HEAD、OPTIONS 等幂等方法生效

## 在线测试报告

- Allure 报告：https://lxd111ai.github.io/api-test-demo/
- 每次 push 到 `main` 分支后，由 GitHub Actions 自动运行测试并更新报告

## 持续集成

- push 到 `main` 或向 `main` 提 Pull Request 时，由 GitHub Actions 在 Ubuntu 环境自动触发
- 自动安装依赖，先运行公开 Mock 接口用例（13 条），再启动本地 mini 服务运行本地用例（29 条）
- 自动生成 Allure HTML 报告；合并到 `main` 后部署到 GitHub Pages
- 测试结果、报告和 mini 服务日志会作为构建产物上传，方便失败时排查

![API Tests](https://github.com/lxd111ai/api-test-demo/actions/workflows/api-tests.yml/badge.svg)

## 本地 mini 被测服务（Flask + SQLite）

公开的 JSONPlaceholder 是 Mock 接口，不鉴权、不校验字段、不落库，因此 401/403/422、越权、幂等和数据库副作用此前只停留在用例设计中。为把这些规则落地为可执行自动化测试，项目内新增了本地 Flask + SQLite mini 被测服务。启动与运行方式见上文「环境配置与运行」。

### 服务能力与覆盖场景（本地用例共 29 条）

- **401 未认证**：未携带或携带无效 `Authorization: Bearer <token>` 返回 401
- **403 越权**：创建时 Token 用户与请求体 `userId` 不一致、查询他人单条帖子、按 `userId` 过滤查询他人数据，均返回 403
- **422 参数校验**：缺少 `title` / `body` / `userId`；`title` 为空串、纯空格或非字符串；`title` 长度 > 100、`body` 长度 > 1000；`userId` 传 `"abc"`、`-1`、`true`、`1.5` 等弱类型/非法值，均返回 422 且不落库
- **合法边界**：`title` 1 字符 + `body` 1000 字符、`title` 100 字符 + `body` 1 字符，均创建成功
- **404 / 201 / 200 主流程**：创建帖子、查询单条、列表查询、查询不存在资源返回 404
- **列表数据隔离**：不带 `userId` 查询列表时只返回当前 Token 用户的数据
- **409 重复冲突**：同一用户相同 `title` 重复创建返回 409，数据库只保留 1 条
- **幂等键 Idempotency-Key**：相同用户相同 key 重放返回首次创建结果，不新增记录
- **数据库落库断言**：创建成功后查询 SQLite `posts` 表，校验 `title`/`body`/`user_id` 真正持久化；参数错误时确认未写入
- **JSON Schema 契约校验**：对创建、单条查询、列表查询响应做结构、类型、必填字段校验
- **数据隔离**：测试通过 `/_reset` 在每个用例前清空 `posts` 与 `idempotency_keys`
- **并发幂等与冲突**：相同 Idempotency-Key 并发 10 次只创建一条；相同 title 不同 key 并发 10 次只有一个成功，其余 409
### 测试账号（Token）

| Token | 对应用户 |
|---|---|
| `test-token` | 用户 1 |
| `user2-token` | 用户 2 |

请求时放在请求头中：`Authorization: Bearer <token>`。

## 协作与质量门禁

- 功能开发使用 feature 分支，通过 Pull Request 合并到 `main`
- PR 自动触发 GitHub Actions，依次运行公开接口用例和本地服务用例；检查通过后合并
- 合并到 `main` 后自动重新生成 Allure 报告并部署到 GitHub Pages
- `local_service` 用例在 CI 中由流水线自动启动 mini 服务后执行；本地单独运行时需先手动启动服务，见上文「环境配置与运行」
