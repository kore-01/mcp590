# 查看 POST 请求日志

```bash
# 实时查看日志，同时测试
journalctl -u stock-mcp -f
```

在另一个窗口执行：
```bash
# 模拟 POST 请求
curl -X POST "https://mcp.590.net/messages?session_id=test123" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  -v 2>&1 | head -30
```

或者简化测试：
```bash
curl -X POST "http://127.0.0.1:8081/messages?session_id=test" -d "test" -v 2>&1
```

把两个结果都发给我！
