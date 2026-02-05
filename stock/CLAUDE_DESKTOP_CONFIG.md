# Claude Desktop 配置指南

## 配置文件位置

### Windows
```
%APPDATA%\Claude\settings.json
```

### macOS
```
~/Library/Application Support/Claude/settings.json
```

### Linux
```
~/.config/Claude/settings.json
```

## 配置内容

### 方式一：本地运行（推荐测试用）

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "command": "D:\\ai\\stock-analysis-mcp\\venv\\Scripts\\python.exe",
      "args": [
        "D:\\ai\\stock-analysis-mcp\\server.py"
      ],
      "env": {
        "DEEPSEEK_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

### 方式二：服务器部署（推荐日常使用）

如果部署到 193.112.101.212 服务器，使用 SSE 传输：

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "http://193.112.101.212:8080/sse"
    }
  }
}
```

或使用域名：

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "https://mcp.590.net/sse"
    }
  }
}
```

## 使用示例

配置完成后，重启 Claude Desktop，然后可以：

### 1. 分析单只股票

```
用户：分析一下福建金森（002679）

Claude：我来为您分析福建金森这只股票。

[调用 analyze_stock 工具，stock_code="002679"]

... 返回完整的AI分析报告 ...
```

### 2. 对比多只股票

```
用户：对比一下福建金森、贵州茅台和平安银行

Claude：我来获取这三只股票的概况进行对比。

[调用 batch_analyze 工具，stock_codes="002679,600519,000001"]

... 返回对比结果 ...
```

### 3. 快速点评

```
用户：看看002679今天怎么样

Claude：[调用 quick_analysis 工具]

💰 现价: 11.66元，涨跌幅: -3.8%
📊 数据已获取，完整报告包含: ...
```

### 4. 获取原始数据

```
用户：获取002679的完整原始数据

Claude：[调用 get_raw_stock_data 工具]

... 返回包含30日历史、技术指标、筹码分布等的完整数据 ...
```

## 故障排查

### 工具未显示

1. 检查配置路径是否正确
2. 重启 Claude Desktop
3. 查看 Claude 的开发者控制台（Cmd/Ctrl + Shift + D）

### 调用失败

1. 检查 date.590.net 是否可访问
2. 检查 API Key 是否配置正确
3. 查看 `logs/mcp-server.log` 日志

### 超时问题

如果分析时间较长，可以：
1. 先使用 `get_raw_stock_data` 获取数据
2. 或使用 `quick_analysis` 快速点评
3. 调整 `config.json` 中的 `timeout` 值

## 高级配置

### 自定义提示词

修改 `server.py` 中的 `_build_analysis_prompt` 方法，自定义AI分析的提示词。

### 添加新工具

在 `server.py` 中添加新的 `@mcp.tool()` 装饰的函数。

## 安全建议

1. 不要在公开场合分享包含API Key的配置
2. 服务器部署时建议启用认证
3. 定期更换 API Key
