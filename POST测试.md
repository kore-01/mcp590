# POST 测试

```bash
# 测试 POST 到 /messages
# 注意：这会返回 422（因为数据格式不对），但不应该返回 307/405
curl -X POST "http://127.0.0.1:8081/messages?session_id=test123" \
  -H "Content-Type: application/json" \
  -d '{"test": 1}' \
  -w "\nHTTP Code: %{http_code}\n" 2>&1
```

执行这个命令，告诉我返回什么 HTTP 状态码！
