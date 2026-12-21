# 测试报告示例

- 项目/需求：JSONPlaceholder 帖子接口自动化回归测试
- 版本/commit：`main` 分支最新提交（CI 自动触发）
- 测试环境：GitHub Actions Ubuntu-latest / Python 3.12 / `https://jsonplaceholder.typicode.com`
- 测试时间：2026-12-21
- 测试人员：个人项目（自动化 CI 执行）
- 仓库地址：https://github.com/lxd111ai/api-test-demo
- 在线 Allure 报告：https://lxd111ai.github.io/api-test-demo/

## 测试范围

### 已覆盖接口与场景
- `GET /posts`：返回列表、状态码 200、返回类型为 list、列表非空、关键字段 `id/title/userId`
- `GET /posts/{id}`：单条查询、状态码 200、返回类型为 dict、`id` 与请求一致
- `POST /posts`：YAML 参数化创建（2 组数据）、状态码 201、返回 `id` 且 `title/body` 与入参一致
- `PUT /posts/1`：YAML 数据更新、状态码 200、返回 title 已更新
- `DELETE /posts/1`：状态码 200、返回空对象 `{}`
- 多 ID 参数化查询：`post_id` 为 1/2/3，状态码 200 且返回 `id` 匹配
- 异常场景：`GET /posts/999999` 返回 404 且响应为 `{}`
- 边界场景：`POST /posts` 空请求体 `{}`，记录 mock 接口返回 201 的实际行为
- 查询参数过滤：`GET /posts?userId=1/2` 返回列表，且列表内所有 `userId` 符合过滤条件

### 不测范围及原因
- 登录鉴权、Token 过期、越权 IDOR（401/403/404 权限差异）：JSONPlaceholder 为公开 mock 接口，无鉴权体系
- 字段类型/必填/长度强校验（400/422）：mock 接口不做业务参数校验
- 真实数据持久化与数据库副作用：mock 接口的写操作不会真实落库
- 并发、限流、性能与安全测试：超出当前练习项目范围
- 上述未自动化场景已在 `test_design.md` 中完成用例设计（TC-01～TC-22），待接入真实业务环境后补充自动化

## 测试数据与策略
- 数据驱动：`data/posts.yaml` 提供新增、修改、过滤参数；多 ID 参数化覆盖 1/2/3
- 配置管理：`API_BASE_URL`、连接/读取超时可环境变量覆盖；默认 `(3, 10)` 秒
- 稳定性策略：`requests.Session` 复用连接；仅对 `GET/HEAD/OPTIONS` 开启失败重试，避免非幂等 POST 重复写入
- 断言策略：状态码 + 返回类型 + 关键字段/过滤条件；异常场景附带 Allure 请求响应附件
- 报告与分层：`PostApi` 封装请求，`logger` 记录状态码，Allure 按 Feature/Story 分组

## 执行结果
- 执行方式：本地 `pytest -v` 与 GitHub Actions 自动执行
- 总用例数：13
- 通过：13
- 失败：0
- 跳过：0
- 通过率：100%
- 执行耗时：本地约 4～5 秒；CI 约 28 秒（含环境安装与报告生成）
- Allure 在线报告：https://lxd111ai.github.io/api-test-demo/

### 用例明细
| 序号 | 用例 | 结果 |
|---|---|---|
| 1 | `test_get_posts_list` | PASSED |
| 2 | `test_get_single_post` | PASSED |
| 3 | `test_create_post[payload0]` | PASSED |
| 4 | `test_create_post[payload1]` | PASSED |
| 5 | `test_update_post` | PASSED |
| 6 | `test_delete_post` | PASSED |
| 7 | `test_get_multiple_posts[1]` | PASSED |
| 8 | `test_get_multiple_posts[2]` | PASSED |
| 9 | `test_get_multiple_posts[3]` | PASSED |
| 10 | `test_get_nonexistent_post` | PASSED |
| 11 | `test_create_post_with_empty_body` | PASSED |
| 12 | `test_filter_posts_by_user[1]` | PASSED |
| 13 | `test_filter_posts_by_user[2]` | PASSED |

## 缺陷统计
- 新增缺陷数：0（本次回归全部通过）
- 阻塞/严重缺陷：0
- 已修复/遗留缺陷：无

### 观察记录（非缺陷，mock 接口特性）
- JSONPlaceholder 不校验字段：`POST /posts` 空请求体 `{}` 仍返回 201 并生成 `id`。
- JSONPlaceholder 写接口不持久化：POST/PUT/DELETE 返回成功，但不会真实修改服务端数据。
- 说明：真实业务接口应对空体/缺必填返回 400/422，并通过数据库断言验证落库；当前自动化按 mock 实际行为记录，避免误判为缺陷。

## 遗留风险
- 鉴权/越权/参数强校验/幂等/并发/数据库副作用未自动化，仅完成用例设计。
- 依赖公开外网接口，受本地网络波动影响；曾出现 TLS `SSLEOFError`，确认属于网络链路问题而非测试代码缺陷，切网络或 CI 云端执行可恢复。
- 缺少真实业务环境与测试数据清理机制，后续接入真实环境需补充造数与清理 fixture。

## 结论与后续行动
- 是否满足发布门禁：满足（13/13 通过，CI 绿色）
- 回归安排：每次 push 到 `main` 由 GitHub Actions 自动执行并更新 Allure 报告
- 后续行动：
  1. 接入真实业务测试环境后，补充 Token 鉴权、越权、字段校验与数据库断言
  2. 将 `test_design.md` 中 TC-01～TC-22 逐步映射为自动化用例
  3. 补充测试数据工厂 fixture（创建 + 清理），防止用例互相污染