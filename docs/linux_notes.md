# 测试常用 Linux 命令笔记

## 为什么测试要会 Linux
- 查看服务日志，定位报错
- 确认进程、端口是否正常
- 运行测试脚本、查看文件与权限
- 在 CI/测试服务器上排查环境问题

---

## 一、10 个核心命令

| 命令 | 作用 | 测试场景示例 |
|---|---|---|
| `cd` | 切换目录 | `cd /app/logs` 进入日志目录 |
| `ls` | 查看目录内容 | `ls -l` 看文件权限和大小 |
| `pwd` | 显示当前路径 | 确认自己在哪台服务器的哪个目录 |
| `cat` | 查看小文件内容 | `cat config.yml` 看测试配置 |
| `tail` | 查看文件末尾，`-f` 实时跟踪 | `tail -f app.log` 实时看日志 |
| `grep` | 按关键字搜索 | `grep -i error app.log` 搜报错 |
| `find` | 按名称/条件找文件 | `find /app -name "*.log"` |
| `ps` | 查看进程 | `ps -ef \| grep python` 看脚本是否在跑 |
| `kill` | 结束进程 | `kill -9 PID` 停掉卡死进程 |
| `chmod` | 修改权限 | `chmod +x run.sh` 给脚本执行权限 |

补充两个常用：
- `curl`：接口/服务连通性检查，如 `curl -I http://localhost:8000`
- `ss -tulnp` / `netstat -tulnp`：看端口是否被监听

---

## 二、测试高频操作

### 1. 实时查看日志并过滤报错
```bash
tail -f app.log | grep -i "error"
```

### 2. 查最近 100 行日志里的异常
```bash
tail -n 100 app.log | grep -i "exception"
```

### 3. 查日志里某个请求 ID
```bash
grep "request_id=abc123" app.log
```

### 4. 确认 Python 测试脚本是否在运行
```bash
ps -ef | grep pytest
```

### 5. 停掉某个进程
```bash
kill -9 <PID>
```

### 6. 给脚本执行权限并运行
```bash
chmod +x run_tests.sh
./run_tests.sh
```

### 7. 检查服务端口
```bash
ss -tulnp | grep 8080
```

### 8. 后台运行并记录日志
```bash
nohup python run.py > run.log 2>&1 &
```

### 9. 看磁盘占用（日志太大导致服务异常时常用）
```bash
df -h
du -sh /app/logs/*
```

---

## 三、测试面试常见问答

**Q：测试时服务报错，你怎么查？**
A：先用 `ps` 确认服务进程在不在，再用 `tail -f` 看实时日志，用 `grep` 搜错误关键字和请求 ID；如果接口不通，用 `curl` 或 `ss` 检查端口和网络连通性。

**Q：日志文件太大打不开怎么办？**
A：不要直接 `cat` 全量文件，用 `tail -n` 看最近部分，或者 `grep` 精确过滤；必要时用 `du` 看目录占用并清理旧日志。

**Q：文件没有执行权限怎么办？**
A：`chmod +x 文件名`，再确认用户对该目录和文件有读写执行权限。