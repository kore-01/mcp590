# 部署指南 - 股票分析MCP服务器

## 方案一：本地部署（Windows/Linux/Mac）

### 1. 安装

```bash
# Windows
install.bat

# Linux/Mac
./install.sh
```

### 2. 配置API Key

编辑 `config.json`：

```json
{
  "ai": {
    "api_key": "sk-your-deepseek-api-key"
  }
}
```

### 3. 启动

```bash
# Windows
start.bat

# Linux/Mac
./start.sh
```

### 4. Claude Desktop 配置

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "command": "D:\\ai\\stock-analysis-mcp\\venv\\Scripts\\python.exe",
      "args": ["D:\\ai\\stock-analysis-mcp\\server.py"]
    }
  }
}
```

---

## 方案二：服务器部署（193.112.101.212）

### 方式A：stdio模式（推荐）

```bash
# 1. 上传代码
scp -r stock-analysis-mcp root@193.112.101.212:/www/wwwroot/

# 2. 服务器安装
ssh root@193.112.101.212
cd /www/wwwroot/stock-analysis-mcp
./install.sh

# 3. 配置API Key
vi config.json

# 4. 创建systemd服务
./deploy.sh
```

Claude Desktop 配置：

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

### 方式B：SSE模式（支持远程访问）

```bash
# 1. 部署代码（同上）

# 2. 启动SSE服务器
./start_sse.sh
# 或
python server_sse.py

# 3. 配置Nginx反向代理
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
        proxy_cache off;
        proxy_read_timeout 86400s;
    }

    location /messages {
        proxy_pass http://127.0.0.1:8080/messages;
    }
}
```

Claude Desktop 配置：

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "https://mcp.590.net/sse"
    }
  }
}
```

---

## 常用命令

```bash
# 启动服务
systemctl start stock-mcp

# 停止服务
systemctl stop stock-mcp

# 查看状态
systemctl status stock-mcp

# 查看日志
journalctl -u stock-mcp -f
tail -f /www/wwwroot/stock-analysis-mcp/logs/mcp-server.log

# 重启服务
systemctl restart stock-mcp
```

---

## 域名配置

### DNS解析

```
mcp.590.net A记录 -> 193.112.101.212
```

### SSL证书（可选）

```bash
# 使用Certbot
apt install certbot python3-certbot-nginx
certbot --nginx -d mcp.590.net
```

---

## 故障排查

### 服务无法启动

1. 检查日志：`journalctl -u stock-mcp -n 50`
2. 检查依赖：`pip list | grep mcp`
3. 手动运行测试：`./start.sh`

### 数据获取失败

1. 检查 date.590.net 可访问性
2. 检查防火墙设置
3. 查看 `logs/mcp-server.log`

### AI分析失败

1. 检查 API Key 是否正确
2. 检查 Deepseek API 余额
3. 查看日志中的错误信息

---

## 更新部署

```bash
# 1. 停止服务
systemctl stop stock-mcp

# 2. 备份配置
cp config.json config.json.bak

# 3. 更新代码
git pull origin main
# 或重新上传代码

# 4. 更新依赖
source venv/bin/activate
pip install -r requirements.txt

# 5. 恢复配置
cp config.json.bak config.json

# 6. 启动服务
systemctl start stock-mcp
```
