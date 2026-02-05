# 🚀 部署指南 - mcp.590.net

## 📦 快速部署（推荐）

### 方式1：宝塔面板部署（最简单）

1. **上传文件**
   - 将 `stock-analysis-mcp.zip` 上传到服务器
   - 解压到 `/www/wwwroot/stock-analysis-mcp`

2. **安装依赖**
   ```bash
   cd /www/wwwroot/stock-analysis-mcp
   python3 -m venv venv
   source venv/bin/activate
   pip install mcp httpx starlette uvicorn -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

3. **配置API Key**
   ```bash
   vi config.json
   # 修改 ai.api_key 为你的 Deepseek API Key
   ```

4. **配置Nginx**
   - 宝塔面板 → 网站 → 添加站点
   - 域名: `mcp.590.net`
   - 反向代理到 `http://127.0.0.1:8080`
   - 或直接使用 `nginx-mcp.conf`

5. **启动服务**
   ```bash
   ./start_sse.sh
   # 或后台运行
   nohup ./start_sse.sh > logs/server.log 2>&1 &
   ```

### 方式2：Systemd服务部署

```bash
# 1. 上传并解压文件到 /www/wwwroot/stock-analysis-mcp

# 2. 运行安装脚本
cd /www/wwwroot/stock-analysis-mcp
./setup-server.sh

# 3. 配置API Key
vi config.json

# 4. 启动服务
systemctl start stock-mcp
systemctl enable stock-mcp
```

---

## ⚙️ Claude Desktop 配置

配置完成后，在Claude Desktop中添加：

```json
{
  "mcpServers": {
    "stock-analyzer": {
      "url": "https://mcp.590.net/sse"
    }
  }
}
```

配置文件位置：
- **Windows**: `%APPDATA%\Claude\settings.json`
- **macOS**: `~/Library/Application Support/Claude/settings.json`
- **Linux**: `~/.config/Claude/settings.json`

---

## 🔧 服务器配置检查清单

### 1. 域名DNS
```
mcp.590.net A记录 → 193.112.101.212 ✅ 已配置
```

### 2. Nginx配置
```nginx
server {
    listen 80;
    server_name mcp.590.net;

    location / {
        proxy_pass http://127.0.0.1:8081;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_buffering off;
        proxy_read_timeout 86400s;
    }
}
```

### 3. 防火墙
```bash
# 确保8080端口可被本地访问
iptables -A INPUT -p tcp --dport 8080 -s 127.0.0.1 -j ACCEPT

# 确保80端口开放
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
```

---

## ✅ 验证部署

### 测试MCP服务
```bash
# 1. 检查服务运行
curl https://mcp.590.net/sse
# 应该返回 SSE 流数据

# 2. 检查数据源
curl -X POST https://date.590.net/api/generate \
  -H "Content-Type: application/json" \
  -d '{"stock_code":"002679"}'
```

### 查看日志
```bash
# 服务日志
tail -f /www/wwwroot/stock-analysis-mcp/logs/mcp-server.log

# Systemd日志
journalctl -u stock-mcp -f
```

---

## 🛠️ 常见问题

### 1. 端口被占用
```bash
# 查看8080端口占用
netstat -tulpn | grep 8080

# 修改 server_sse.py 中的端口
# 将 8080 改为其他端口，如 8081
```

### 2. 依赖安装失败
```bash
# 手动安装
source venv/bin/activate
pip install mcp httpx starlette uvicorn --upgrade
```

### 3. Nginx 502错误
```bash
# 检查服务是否运行
systemctl status stock-mcp

# 检查端口监听
netstat -tulpn | grep 8080
```

---

## 📋 文件说明

| 文件 | 用途 |
|------|------|
| `server_sse.py` | SSE模式服务器主程序 |
| `config.json` | 配置文件（API Key等） |
| `nginx-mcp.conf` | Nginx配置模板 |
| `setup-server.sh` | 一键安装脚本 |
| `start_sse.sh` | 启动脚本 |

---

## 🔐 安全配置（生产环境）

### 添加访问控制
```nginx
# 限制访问IP
location / {
    allow 你的IP地址;
    deny all;

    proxy_pass http://127.0.0.1:8081;
    # ...
}
```

### 启用HTTPS
```bash
# 申请证书
certbot --nginx -d mcp.590.net

# 或宝塔面板一键申请SSL
```

---

部署完成后，用户只需在Claude Desktop中添加一行配置即可使用股票分析功能！
