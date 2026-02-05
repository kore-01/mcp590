# SSH 连接服务器

由于 terminal 服务在 Windows 上有限制，请直接在你的终端里执行：

```bash
ssh root@193.112.101.212 -p 22
# 密码: Fj445397@
```

连接后，执行 MCP 服务器诊断：

```bash
# 1. 检查服务状态
systemctl status stock-mcp --no-pager

# 2. 查看最近日志
journalctl -u stock-mcp -n 20 --no-pager

# 3. 测试本地端口
curl -s http://127.0.0.1:8081/sse | head -3

# 4. 测试 POST
curl -X POST "http://127.0.0.1:8081/messages?session_id=test" \
  -d "test" \
  -w "\nHTTP Code: %{http_code}\n" 2>&1
```

把结果复制给我！
