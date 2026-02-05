# Claude Desktop 连接问题排查

## 服务器端状态 ✅

从 curl 输出看，服务器完全正常：
- SSL 证书验证通过
- SSE 端点返回正常
- HTTP/1.1 200 OK

**问题在 Claude Desktop 端**

---

## 排查步骤

### 1. 检查 Claude Desktop 配置文件

**文件位置**：
```
Windows: %APPDATA%\Claude\settings.json
```

**按 Win+R，输入**：
```
%APPDATA%\Claude\settings.json
```

**正确的配置内容**：
```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "https://mcp.590.net/sse"
    }
  }
}
```

**常见问题**：
- ❌ 不要把配置放在 `"mcpServers"` 外面
- ❌ 不要在 URL 后面加 `/`
- ❌ 不要漏掉逗号

---

### 2. 完全重启 Claude Desktop

**必须完全退出**：
1. 关闭 Claude 窗口
2. 右下角系统托盘找到 Claude 图标
3. **右键图标 → 退出**（Quit）
4. 等待 5 秒
5. 重新打开 Claude
6. 等待 10-15 秒（MCP 初始化需要时间）

---

### 3. 查看 Claude 开发者工具

1. 打开 Claude Desktop
2. 按 `Ctrl + Shift + D`
3. 点击 **Console** 标签
4. 查看红色错误信息

**截图给我看**，或告诉我错误内容。

---

### 4. 检查 Claude 版本

1. 打开 Claude
2. 点击左下角用户头像
3. 选择 **About**
4. 告诉我版本号

**要求**：Claude Desktop 版本需要支持 MCP（较新版本）

---

### 5. 测试简单命令

重启 Claude 后，先输入：
```
你好
```

看是否正常回复，不要直接测试股票分析。

---

### 6. 检查 Windows 防火墙/代理

如果你使用了：
- VPN
- 代理软件
- 公司网络

尝试：
1. 关闭 VPN/代理
2. 或者把 `mcp.590.net` 加入白名单

---

### 7. 尝试 stdio 模式（备选方案）

如果 SSE 模式一直不行，改用 SSH 模式：

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "command": "ssh",
      "args": [
        "root@193.112.101.212",
        "cd /www/wwwroot/stock-analysis-mcp && source venv/bin/activate && python server_sse.py"
      ]
    }
  }
}
```

**注意**：需要配置 SSH 免密登录

---

## 请提供以下信息

1. **Claude Desktop 版本号**
2. **settings.json 内容**（脱敏后）
3. **开发者工具 Console 中的错误**（截图或文字）
4. **是否使用 VPN/代理**

这样我能精确定位问题！
