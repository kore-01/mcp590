# Claude Desktop 连接排查清单

## 服务器端状态 ✅
- SSE 连接正常
- Ping 心跳正常
- 服务运行正常

**问题在 Claude Desktop 端**

---

## 排查步骤

### 1. 检查 Claude Desktop 版本

打开 Claude → 左下角头像 → About

**需要的版本**: 支持 MCP 的版本（较新）

如果版本太旧，去 https://claude.ai/download 下载最新版

---

### 2. 检查配置文件

**文件位置**:
```
Windows: %APPDATA%\Claude\settings.json
```

**按 Win+R，输入**: `%APPDATA%\Claude\settings.json`

**正确的配置**:
```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "https://mcp.590.net/sse"
    }
  }
}
```

**常见错误**:
- ❌ 有语法错误（括号不匹配、少了逗号）
- ❌ URL 写错了（比如 http 而不是 https）
- ❌ 配置放错位置（不在 mcpServers 里面）

**验证 JSON 格式**:
把内容复制到 https://jsonlint.com/ 检查是否合法

---

### 3. 完全重启 Claude Desktop

**必须完全退出**:
1. 关闭 Claude 窗口
2. 右下角系统托盘找到 Claude 图标
3. **右键 → Quit**（完全退出）
4. 等待 5 秒
5. 重新打开 Claude
6. 等待 10-15 秒（MCP 初始化需要时间）

---

### 4. 查看 Claude 开发者工具

1. 打开 Claude Desktop
2. 按 `Ctrl + Shift + D`
3. 点击 **Console** 标签
4. 看红色错误信息

**截图给我看**，或告诉我错误内容

常见错误：
- `Failed to fetch` - 网络问题
- `CORS error` - 跨域问题
- `Connection refused` - 连接被拒绝
- `MCP error` - MCP 协议错误

---

### 5. 检查网络/防火墙/VPN

**检查清单**:
- [ ] 是否使用了 VPN？（尝试关闭）
- [ ] 是否使用了代理软件？（尝试关闭）
- [ ] 公司网络？（可能被防火墙拦截）
- [ ] Windows Defender？（尝试关闭）

**测试网络**:
在浏览器打开: https://mcp.590.net/sse

应该能看到 `event: endpoint` 的数据流

---

### 6. 尝试清除缓存

**Windows**:
```
1. 关闭 Claude
2. 删除文件夹: %APPDATA%\Claude\Cache
3. 删除文件夹: %APPDATA%\Claude\CachedData
4. 重新打开 Claude
```

---

### 7. 备选方案：使用 stdio 模式

如果 SSE 模式一直不行，改用 SSH 模式：

**配置改为**:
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

**注意**: 需要配置 SSH 免密登录

---

## 请提供以下信息

1. **Claude Desktop 版本号**（About 里看的）
2. **settings.json 内容**（脱敏后发给我）
3. **开发者工具 Console 截图**（Ctrl+Shift+D）
4. **是否使用 VPN/代理**

这样我能精准定位问题！
