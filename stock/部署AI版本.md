# MCP 服务器 AI 版本部署指南

## 新增文件清单

| 文件 | 说明 |
|------|------|
| `ai_analyzer.py` | AI 分析模块（支持 Kimi-for-coding） |
| `server_sse_ai.py` | 带 AI 分析的 MCP 服务器 |
| `config.json` | 配置文件（已包含 Kimi API Key） |

---

## 服务器部署步骤

### 1. 上传文件到服务器

将以下文件上传到 `/www/wwwroot/stock-analysis-mcp/`：
- `ai_analyzer.py`
- `server_sse_ai.py`
- `config.json`

### 2. 替换服务器文件

```bash
cd /www/wwwroot/stock-analysis-mcp

# 备份旧文件
mv server_sse.py server_sse_backup.py

# 使用新版
mv server_sse_ai.py server_sse.py
```

### 3. 重启服务

```bash
# 停止旧服务
systemctl stop stock-mcp

# 启动新服务
systemctl start stock-mcp

# 查看状态
systemctl status stock-mcp
```

### 4. 验证

```bash
# 检查端口
netstat -tulpn | grep 8081

# 测试连接
curl https://mcp.590.net/sse
```

---

## 测试 AI 分析

在 Claude Desktop 中输入：

```
分析一下 002679
```

Claude 会：
1. 调用 `analyze_stock` 工具
2. 获取股票数据
3. **调用 Kimi-for-coding 生成 AI 分析**
4. 返回完整报告（数据 + AI 分析）

---

## AI 分析内容

AI 会提供以下分析：
1. **核心观点** - 投资评级 + 核心理由
2. **技术面分析** - 趋势、支撑压力、技术指标
3. **资金面分析** - 主力动向、筹码分布
4. **操作策略** - 短期/中期策略、目标价
5. **风险提示** - 风险因素、风险等级

---

## 注意事项

1. **响应时间** - AI 分析需要 5-15 秒，比纯数据慢
2. **可选择关闭 AI** - 如果不想等，可以说"获取原始数据"或设置 `use_ai: false`
3. **API 安全** - config.json 包含 API Key，注意文件权限

---

## 故障排查

如果 AI 分析失败：

```bash
# 查看日志
tail -f /www/wwwroot/stock-analysis-mcp/logs/mcp-server.log

# 检查配置文件
cat /www/wwwroot/stock-analysis-mcp/config.json | grep -A5 '"ai"'
```

常见问题：
1. **403 错误** - Headers 配置正确，应该没问题
2. **超时** - 网络问题，会回退到原始数据
3. **Key 无效** - 检查 config.json 中的 api_key
