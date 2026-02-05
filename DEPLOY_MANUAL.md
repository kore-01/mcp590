# 手动部署指南

由于SSH连接问题，请按以下步骤手动部署到服务器 193.112.101.212。

## 方法一：使用FinalShell/宝塔面板上传

### 1. 连接服务器
- 使用 FinalShell 或宝塔面板连接服务器
- IP: `193.112.101.212`
- 账号: `root`
- 密码: `Fj445397@`

### 2. 上传文件
将 `D:\ai\stock-analysis-mcp` 目录上传到服务器的 `/www/wwwroot/` 目录。

### 3. 执行安装命令

```bash
cd /www/wwwroot/stock-analysis-mcp

# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 创建日志目录
mkdir -p logs
```

### 4. 配置API Key

```bash
vi config.json
```

修改为：
```json
{
  "server": {
    "name": "stock-analyzer",
    "version": "1.0.0"
  },
  "data_source": {
    "url": "https://date.590.net",
    "timeout": 120
  },
  "ai": {
    "enabled": true,
    "provider": "deepseek",
    "model": "deepseek-chat",
    "api_key": "sk-your-deepseek-api-key-here",
    "max_tokens": 4000,
    "temperature": 0.7
  },
  "logging": {
    "level": "INFO",
    "file": "logs/mcp-server.log"
  }
}
```

### 5. 创建Systemd服务

```bash
cat > /etc/systemd/system/stock-mcp.service << 'EOF'
[Unit]
Description=Stock Analysis MCP Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/www/wwwroot/stock-analysis-mcp
ExecStart=/www/wwwroot/stock-analysis-mcp/venv/bin/python server.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

# 重载systemd
systemctl daemon-reload

# 启动服务
systemctl start stock-mcp

# 设置开机自启
systemctl enable stock-mcp

# 查看状态
systemctl status stock-mcp
```

## 方法二：使用宝塔面板部署

### 1. 登录宝塔面板
- 访问：`http://193.112.101.212:8888`（或你的宝塔端口）

### 2. 上传文件
- 进入「文件」管理
- 上传到 `/www/wwwroot/stock-analysis-mcp`

### 3. 创建Python项目
- 进入「网站」→「Python项目」
- 添加项目：
  - 项目路径: `/www/wwwroot/stock-analysis-mcp`
  - Python版本: 3.10+
  - 启动方式: `python server.py`
  - 端口: 不占用（stdio模式）

### 4. 配置守护进程
- 使用「Supervisor」添加守护进程：
  - 名称: `stock-mcp`
  - 启动命令: `/www/wwwroot/stock-analysis-mcp/venv/bin/python /www/wwwroot/stock-analysis-mcp/server.py`
  - 运行目录: `/www/wwwroot/stock-analysis-mcp`

## 部署后配置

### Claude Desktop 配置（stdio模式）

编辑配置文件：
- Windows: `%APPDATA%\Claude\settings.json`
- macOS: `~/Library/Application Support/Claude/settings.json`

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "command": "ssh",
      "args": [
        "root@193.112.101.212",
        "/www/wwwroot/stock-analysis-mcp/venv/bin/python",
        "/www/wwwroot/stock-analysis-mcp/server.py"
      ]
    }
  }
}
```

### 使用SSE模式（可选）

如需使用HTTP SSE模式，修改启动命令：

```bash
# 编辑服务文件
vi /etc/systemd/system/stock-mcp.service

# 修改 ExecStart 行
ExecStart=/www/wwwroot/stock-analysis-mcp/venv/bin/python server_sse.py

# 重载并重启
systemctl daemon-reload
systemctl restart stock-mcp
```

Nginx配置：

```nginx
server {
    listen 80;
    server_name mcp.590.net;

    location /sse {
        proxy_pass http://127.0.0.1:8080/sse;
        proxy_http_version 1.1;
        proxy_set_header Connection '';
        proxy_buffering off;
        proxy_read_timeout 86400s;
    }

    location /messages {
        proxy_pass http://127.0.0.1:8080/messages;
    }
}
```

Claude配置：
```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "http://mcp.590.net/sse"
    }
  }
}
```

## 验证部署

```bash
# 查看日志
tail -f /www/wwwroot/stock-analysis-mcp/logs/mcp-server.log

# 测试数据获取
curl -X POST https://date.590.net/api/generate \
  -H "Content-Type: application/json" \
  -d '{"stock_code":"002679"}'
```

## 常见问题

### 1. 服务启动失败
```bash
# 检查Python版本
python3 --version

# 手动测试启动
cd /www/wwwroot/stock-analysis-mcp
source venv/bin/activate
python server.py
```

### 2. 数据获取失败
- 检查 `date.590.net` 是否可访问
- 查看日志: `tail -f logs/mcp-server.log`

### 3. AI分析失败
- 检查API Key是否正确
- 检查Deepseek API余额
