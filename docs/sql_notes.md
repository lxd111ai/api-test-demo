# 测试常用 SQL 笔记

## 为什么测试要会 SQL
- 查数据：验证接口返回、页面展示与数据库是否一致
- 造数据：构造边界、异常、关联测试数据
- 查脏数据：找孤儿数据、重复数据、状态不一致数据
- 定位问题：接口报错或数据异常时，核对库里的真实状态

对应练习脚本：`examples/sql_practice.py`（使用 SQLite，语法与 MySQL 常用增删改查基本一致）

---

## 一、基础增删改查

### 查询
```sql
SELECT id, title, status
FROM posts
WHERE user_id = 1
ORDER BY id;
```

### 新增
```sql
INSERT INTO posts (id, user_id, title, status)
VALUES (6, 1, '接口测试补充', 'draft');
```

### 修改
```sql
UPDATE posts
SET title = 'pytest 入门（已更新）'
WHERE id = 1;
```

### 删除
```sql
DELETE FROM posts
WHERE id = 5;
```

> 测试重点：执行 `UPDATE` / `DELETE` 后，不能只看影响行数，要再 `SELECT` 验证结果是否符合预期。

---

## 二、测试高频场景

### 1. 关联表查询（JOIN）
验证接口返回的文章是否带出正确的作者信息：
```sql
SELECT p.id, p.title, u.name AS author
FROM posts p
JOIN users u ON p.user_id = u.id
ORDER BY p.id;
```

### 2. 查没有关联数据的“孤儿/脏数据”
例如找“没有任何文章的用户”：
```sql
SELECT u.id, u.name
FROM users u
LEFT JOIN posts p ON u.id = p.user_id
WHERE p.id IS NULL;
```
反向也可以查无效外键：文章 `user_id` 在用户表中不存在。

### 3. 分组统计
验证列表统计数字：
```sql
SELECT u.id, u.name, COUNT(p.id) AS post_count
FROM users u
LEFT JOIN posts p ON u.id = p.user_id
GROUP BY u.id, u.name
ORDER BY u.id;
```

### 4. 模糊查询与状态过滤
```sql
SELECT id, title, status
FROM posts
WHERE title LIKE '%pytest%' AND status = 'published';
```

### 5. 分页查询
```sql
SELECT *
FROM posts
ORDER BY id
LIMIT 10 OFFSET 0;
```

### 6. 重复数据检查
```sql
SELECT email, COUNT(*) AS cnt
FROM users
GROUP BY email
HAVING COUNT(*) > 1;
```

### 7. 空值检查
```sql
SELECT *
FROM posts
WHERE user_id IS NULL;
```

---

## 三、测试面试常见问答

**Q：接口测试为什么要查数据库？**
A：接口返回成功不代表数据真的落库或状态正确，需要查库确认字段、关联数据、状态流转和幂等结果。

**Q：LEFT JOIN 和 INNER JOIN 的区别？**
A：INNER JOIN 只返回两表匹配上的数据；LEFT JOIN 保留左表全部记录，右表没匹配到会补 NULL，适合查缺失关联的脏数据。

**Q：发现接口返回和数据库不一致怎么排查？**
A：先确认查询条件、缓存、事务提交时间；再对比接口请求日志和数据库记录；最后判断是接口逻辑问题、数据同步问题还是环境数据问题。