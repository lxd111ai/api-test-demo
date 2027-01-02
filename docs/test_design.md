# 创建帖子接口测试用例设计

## 接口契约（按真实业务接口设计）
- 接口：`POST /posts`
- 鉴权：需要 `Authorization: Bearer <token>`
- 幂等性：支持 `Idempotency-Key` 请求头，同 key 重放返回首次结果，不新增记录
- 请求体：
  - `title`：必填，字符串，trim 后长度 1–100
  - `body`：必填，字符串，trim 后长度 1–1000
  - `userId`：必填，正整数（拒绝字符串、负数、布尔 `true`、浮点 `1.5`），且必须与 Token 对应用户一致
- 唯一性：同一用户相同 `title` 重复创建返回 `409 Conflict`
- 说明：JSONPlaceholder 是公开 Mock 接口，不鉴权、不校验字段、不落库。真实业务规则以本地 Flask + SQLite mini 被测服务和自动化用例为准。

## 自动化落地状态

- **公开 Mock 观察用例**：`test_posts.py`，共 13 条
  - 用途：验证请求构造、HTTP 方法、状态码、返回结构、YAML 数据驱动与参数化
  - 结论边界：JSONPlaceholder 写操作不持久化，不能据此证明真实新增/修改/删除成功
- **本地 Mini 服务业务规则用例**：`test_mini_service.py`，共 29 条（含参数化展开）
  - 覆盖：401 未认证、403 越权创建/越权单条读取/越权列表读取/列表隔离、422 必填缺失/合法边界/超长边界/空值与非字符串/弱类型、404、201 落库断言、409 重复冲突、Idempotency-Key 幂等重放、JSON Schema 响应契约/并发幂等与并发冲突
  - 隔离：每个用例前调用 `/_reset` 清空 `posts` 与 `idempotency_keys`
- **设计覆盖待真实环境/后续自动化**：JWT 过期与刷新、RBAC 角色权限、限流 429、超大请求体 413、Content-Type 415、405 方法不允许、注入/XSS 实际防护、错误响应脱敏等

## 测试用例映射表

| 编号 | 场景分类 | 用例标题 | 输入/条件 | 预期结果 | 自动化状态 |
|---|---|---|---|---|---|
| TC-01 | 正常 | 合法参数创建帖子 | 有 token；title/body/userId=1 | 201 + 返回字段一致 + SQLite 落库 | 已自动化（local_service） |
| TC-02 | 正常 | 边界合法长度 | title 1 字符 + body 1000 字符；title 100 字符 + body 1 字符 | 201 + 落库 | 已自动化（local_service 参数化） |
| TC-04 | 必填缺失 | 缺少 body | 只传 title、userId | 422，提示 body，不落库 | 已自动化（local_service 参数化） |
| TC-05 | 必填缺失 | 缺少 userId | 只传 title、body | 422，提示 userId，不落库 | 已自动化（local_service 参数化） |
| TC-06 | 类型错误 | title 传非字符串 | title=12345 | 422，不落库 | 已自动化（local_service 参数化） |
| TC-07 | 类型错误 | userId 传字符串/负数/布尔/浮点 | `"abc"` / `-1` / `true` / `1.5` | 422，不落库 | 已自动化（local_service 参数化） |
| TC-08 | 边界长度 | title 超长 101 | title 长度 101 | 422，提示 title | 已自动化（local_service） |
| TC-09 | 边界长度 | body 超长 1001 | body 长度 1001 | 422，提示 body | 已自动化（local_service） |
| TC-10 | 重复提交 | 同一用户相同 title 重复创建 | 连续两次相同 payload | 第二次 409，数据库只有 1 条 | 已自动化（local_service） |
| TC-11 | 幂等键 | 相同 Idempotency-Key 重放 | 同 key 连续提交两次 | 返回同一 id，数据库只有 1 条 | 已自动化（local_service） |
| TC-12 | 未授权 | 不带 Token 创建 | 无 Authorization | 401 | 已自动化（local_service） |
| TC-13 | 未授权 | 不带 Token 查询单条 | 无 Authorization GET /posts/1 | 401 | 已自动化（local_service） |
| TC-14 | 越权创建 | Token 用户 1 传 userId=2 | 创建接口 userId 不一致 | 403 | 已自动化（local_service） |
| TC-15 | 越权读取 | 用户 2 读取用户 1 的单条帖子 | 用户 1 建帖，用户 2 GET /posts/{id} | 403 | 已自动化（local_service） |
| TC-16 | 越权列表 | 按 userId 查询别人帖子 | 用户 1 查 userId=2 | 403 | 已自动化（local_service） |
| TC-17 | 列表隔离 | 不带 userId 查询列表 | 用户 1、2 各建一条，用户 2 查列表 | 只返回用户 2 数据 | 已自动化（local_service） |
| TC-18 | 资源不存在 | 查询不存在 ID | GET /posts/999999 | 404 + error 字段 | 已自动化（local_service） |
| TC-19 | 响应契约 | 创建/单条/列表 JSON Schema | 正常请求后校验返回结构 | 符合 Schema 类型与必填 | 已自动化（local_service） |
| TC-20 | 空字符串 | title 为空串/纯空格 | `""` / `"   "` | 422，不落库 | 已自动化（local_service 参数化） |
| TC-21 | 协议错误 | Content-Type 非 JSON | `text/plain` | 400/415 | 设计覆盖（待真实环境） |
| TC-22 | 非对象请求体 | JSON 为数组/null | `[]` / `null` | 400 | 设计覆盖（待真实环境） |
| TC-23 | 注入/XSS | title 含特殊字符/脚本 | `' OR 1=1--`、`<script>` | 不返回 500，安全处理 | 设计覆盖（待真实环境） |
| TC-24 | 限流/并发 | 短时间高频提交/并发重放 | 连续快速请求 | 429 或幂等无脏数据 | 设计覆盖（待真实环境） |
| TC-25 | 方法不允许 | 对 /posts 发不支持方法 | PUT/DELETE | 405 | 设计覆盖（待真实环境） |   
| TC-26 | 并发幂等 | 相同 Idempotency-Key 并发创建 | 10 线程同时提交相同 key 与 payload | 全部 201、返回同一 id、数据库只有 1 条 | 已自动化（local_service 并发） |
| TC-27 | 并发冲突 | 相同 title 不同 key 并发创建 | 10 线程同时提交相同 title、不同 key | 恰好 1 个 201、其余 409、数据库只有 1 条 | 已自动化（local_service 并发） |

## 并发竞态的发现与修复

- 发现：新增 10 并发用例后，同 key 并发出现多个 201、500 与 409 混合；同 title 不同 key 并发出现两个 201，重复数据落库。
- 原因：创建逻辑是「先查 key/title、再插入」，并发下多个请求同时通过检查；撞幂等键主键的请求无人处理直接 500。
- 修复：`posts(user_id, title)` 唯一索引兜底；`BEGIN IMMEDIATE` 写事务让检查与插入串行化；`IntegrityError` 回查区分同 key 回放（返回首次结果）与 title 冲突（409）；连接加 `busy_timeout` 避免锁等待误报。
- 验证：并发用例连跑 5 次稳定通过，完整本地套件 29 条通过。