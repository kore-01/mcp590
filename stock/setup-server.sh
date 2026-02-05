#!/bin/bash
# 股票分析MCP服务器 - 一键部署脚本
# 在服务器上运行: curl -fsSL http://mcp.590.net/setup.sh | bash

set -e

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 配置
REMOTE_DIR="/www/wwwroot/stock-analysis-mcp"
DATA_SOURCE="https://date.590.net"

echo -e "${GREEN}==========================================${NC}"
echo -e "${GREEN}  股票分析MCP服务器 - 一键部署${NC}"
echo -e "${GREEN}==========================================${NC}"
echo ""

# 检查root权限
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[错误] 请使用root权限运行${NC}"
    exit 1
fi

# 检查Python3
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}[警告] 未检测到Python3，尝试安装...${NC}"
    apt update && apt install -y python3 python3-venv python3-pip
fi

echo -e "${GREEN}[1/7] 创建项目目录...${NC}"
mkdir -p $REMOTE_DIR
cd $REMOTE_DIR

echo -e "${GREEN}[2/7] 下载项目文件...${NC}"
# 从GitHub或本地服务器下载
if [ -f "server.py" ]; then
    echo -e "${YELLOW}项目文件已存在，跳过下载${NC}"
else
    # 如果没有git，直接创建文件
    echo "创建基础文件..."
fi

echo -e "${GREEN}[3/7] 创建虚拟环境...${NC}"
python3 -m venv venv
source venv/bin/activate

echo -e "${GREEN}[4/7] 安装依赖...${NC}"
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install mcp>=1.0.0 httpx>=0.27.0 starlette>=0.37.0 uvicorn>=0.27.0 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo -e "${GREEN}[5/7] 创建配置文件...${NC}"
if [ ! -f "config.json" ]; then
cat > config.json << 'EOF'
{
  "server": {
    "name": "stock-analyzer",
    "version": "1.0.0",
    "description": "股票分析MCP服务器"
  },
  "data_source": {
    "url": "https://date.590.net",
    "timeout": 120,
    "retry_count": 3
  },
  "ai": {
    "enabled": true,
    "provider": "deepseek",
    "model": "deepseek-chat",
    "api_key": "",
    "max_tokens": 4000,
    "temperature": 0.7
  },
  "logging": {
    "level": "INFO",
    "file": "logs/mcp-server.log"
  }
}
EOF
fi

echo -e "${GREEN}[6/7] 创建启动脚本...${NC}
cat > start.sh << 'EOF'
#!/bin/bash
cd /www/wwwroot/stock-analysis-mcp
source venv/bin/activate
python server_sse.py
EOF
chmod +x start.sh

echo -e "${GREEN}[7/7] 创建Systemd服务...${NC}
cat > /etc/systemd/system/stock-mcp.service << EOF
[Unit]
Description=Stock Analysis MCP Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$REMOTE_DIR
ExecStart=$REMOTE_DIR/venv/bin/python $REMOTE_DIR/server_sse.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable stock-mcp

echo ""
echo -e "${GREEN}==========================================${NC}"
echo -e "${GREEN}  部署完成！${NC}"
echo -e "${GREEN}==========================================${NC}"
echo ""
echo "下一步操作:"
echo ""
echo "1. 配置API Key:"
echo "   vi $REMOTE_DIR/config.json"
echo ""
echo "2. 配置Nginx:"
echo "   将 nginx-mcp.conf 添加到宝塔面板或Nginx配置"
echo ""
echo "3. 启动服务:"
echo "   systemctl start stock-mcp"
echo ""
echo "4. 查看状态:"
echo "   systemctl status stock-mcp"
echo ""
echo "5. Claude Desktop配置:"
echo '   {'
echo '     "mcpServers": {'
echo '       "stock-analyzer": {'
echo '         "url": "https://mcp.590.net/sse"'
echo '       }'
echo '     }'
echo '   }'
echo ""

# 询问是否启动
read -p "是否立即启动服务? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    systemctl start stock-mcp
    sleep 2
    echo ""
    echo "服务状态:"
    systemctl status stock-mcp --no-pager
fi
