# 缺陷报告（Bug Report）

- Bug 编号：BUG-001
- 标题：[模块] 操作场景下预期结果未满足
- 严重程度：阻塞 / 严重 / 一般 / 轻微
- 优先级：P0 / P1 / P2 / P3
- 发现环境：test / staging / prod-like
- 发现版本/提交：commit id 或版本号
- 发现人 / 日期：

## 前置条件
- 账号/角色：
- 测试数据：
- 环境配置：

## 复现步骤
1.
2.
3.

## 请求信息
- 接口：
- 方法：
- 请求参数/Headers（脱敏）：

## 预期结果
- 状态码：
- 响应字段：
- 数据库/业务副作用：

## 实际结果
- 状态码：
- 响应片段/截图：
- 数据库实际值：

## 附件
- 请求响应日志 / Allure 报告链接 / 截图

## 备注
- 是否稳定复现：
- 关联用例编号：


```# 缺陷报告示例（模拟/演练）
 > 说明：以下缺陷单用于测试流程演练与项目复盘。其中 BUG-DEMO-001 是基于公开 Mock 接口与真实业务契约差异的模拟提单；BUG-DEMO-002/003 对应本地 mini 服务在编写业务规则测试时暴露、修复并回归的真实闭环记录（服务为教学/自建服务，非生产系统）。

---
```
## BUG-DEMO-001：Mock 接口缺少 title 仍返回 201（契约差异演练）

- Bug 编号：BUG-DEMO-001
- 标题：[帖子接口] POST /posts 缺少 title 仍返回 201 并创建成功
- 严重程度：一般
- 优先级：P1
- 发现环境：JSONPlaceholder Mock
- 关联用例：TC-03（必填缺失：缺少 title）

### 复现步骤
1. 发送 `POST /posts`，body 仅传 `{"body":"missing title","userId":1}`，不传 `title`
2. 观察状态码与响应体

### 预期结果（真实业务契约）
- 返回 400/422，提示 `title` 必填，不创建数据

### 实际结果
- 返回 201 并生成 `id`；属于 Mock 接口不校验字段的实际行为，不是其线上缺陷

### 处理结论
- 在真实业务规则验证中改用本地 mini 服务，由 `test_mini_service.py` 断言 422 并校验数据库未写入

---

## BUG-DEMO-002：单条读取与列表查询存在 IDOR 越权访问（测试暴露 → 修复 → 回归）

- Bug 编号：BUG-DEMO-002
- 标题：[帖子接口] 用户可读取他人单条帖子，且不带 userId 查询列表会返回全部用户数据
- 严重程度：严重
- 优先级：P0
- 发现环境：本地 Flask + SQLite mini 服务
- 关联用例：`test_user2_cannot_read_user1_post`、`test_list_posts_only_returns_current_user_data`

### 复现步骤
1. 用户 1（`Bearer test-token`）创建一条帖子，获得 `id`
2. 用户 2（`Bearer user2-token`）调用 `GET /posts/{id}`
3. 用户 2 调用 `GET /posts`（不带 `userId`）

### 预期结果
- 用户 2 读取用户 1 单条帖子应返回 403
- 不带 `userId` 查询列表时只返回用户 2 自己的帖子

### 实际结果（修复前）
- 单条接口未校验帖子归属，返回 200 且泄露用户 1 数据
- 列表接口未按当前用户过滤，返回所有用户数据

### 修复与回归
- 服务端修复：`GET /posts/<id>` 增加归属校验，归属不匹配返回 403；`GET /posts` 不传 `userId` 时默认按当前 Token 用户过滤
- 新增/执行 2 条越权回归用例，断言 403、列表只包含当前用户数据，全部通过并纳入 CI

---

## BUG-DEMO-003：重复提交缺少 409 冲突控制与幂等键重放支持（演练/暴露 → 修复 → 回归）

- Bug 编号：BUG-DEMO-003
- 标题：[帖子接口] 同一用户相同 title 可重复创建，且重复请求缺少 Idempotency-Key 幂等保护
- 严重程度：一般
- 优先级：P1
- 发现环境：本地 Flask + SQLite mini 服务
- 关联用例：`test_duplicate_title_returns_409_and_db_has_one_row`、`test_idempotency_key_replay_returns_same_post_without_duplicate_row`

### 复现步骤
1. 同一用户连续两次提交相同 `title/body/userId`
2. 同一用户携带相同 `Idempotency-Key` 连续提交两次

### 预期结果
- 无幂等键且 title 重复时，第二次返回 409，数据库只有 1 条
- 携带相同 `Idempotency-Key` 重放时，返回首次创建的同一 `id`，不新增记录

### 实际结果（修复前）
- 未限制重复 title，可能插入多条相同记录
- 未支持 `Idempotency-Key`，重试/重放会产生重复数据

### 修复与回归
- 服务端新增 `idempotency_keys` 表；命中同用户同 key 时返回首次帖子；未带 key 时检查同用户同 title 冲突返回 409
- 补充 2 条自动化用例，断言状态码、返回 id 一致性以及 `COUNT(*) FROM posts = 1`