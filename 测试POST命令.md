# 测试 POST 命令

```bash
# 测试本地 POST
curl -X POST "http://127.0.0.1:8081/messages?session_id=test" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1}' \
  -w "\nHTTP Code: %{http_code}\n" \
  2>&1

# 或者简单测试
curl -X POST "http://127.0.0.1:8081/messages?session_id=test" \
  -d "test" \
  -w "\nHTTP Code: %{http_code}\n" \
  2>&1
```

执行并告诉我返回的 HTTP Code！
