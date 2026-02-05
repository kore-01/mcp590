#!/bin/bash
# 股票分析MCP服务器 - 部署脚本
# 部署到 193.112.101.212 服务器

set -e

# 配置
SERVER_IP="193.112.101.212"
SERVER_USER="root"
REMOTE_DIR="/www/wwwroot/stock-analysis-mcp"
LOCAL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=========================================="
echo "  股票分析MCP服务器 - 部署脚本"
echo "  目标服务器: $SERVER_IP"
echo "=========================================="
echo ""

# 检查本地环境
echo "[1/6] 检查本地环境..."
if [ ! -f "$LOCAL_DIR/server.py" ]; then
    echo "[错误] 未找到 server.py，请在项目目录运行此脚本"
    exit 1
fi

# 检查SSH连接
echo "[2/6] 检查SSH连接..."
if ! ssh -o ConnectTimeout=5 "$SERVER_USER@$SERVER_IP" "echo 'SSH OK'" > /dev/null 2>&1; then
    echo "[错误] 无法连接到服务器 $SERVER_IP"
    echo "请确保:"
    echo "  1. 服务器IP正确"
    echo "  2. SSH密钥已配置"
    echo "  3. 服务器在线"
    exit 1
fi

# 上传代码
echo "[3/6] 上传代码到服务器..."
ssh "$SERVER_USER@$SERVER_IP" "mkdir -p $REMOTE_DIR"
rsync -avz --exclude='venv' --exclude='logs' --exclude='__pycache__' \
    "$LOCAL_DIR/" "$SERVER_USER@$SERVER_IP:$REMOTE_DIR/"

# 服务器端安装
echo "[4/6] 服务器端安装..."
ssh "$SERVER_USER@$SERVER_IP" << EOF
cd $REMOTE_DIR
echo "创建虚拟环境..."
python3 -m venv venv
echo "安装依赖..."
source venv/bin/activate
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo "创建日志目录..."
mkdir -p logs
chmod +x start.sh
EOF

# 配置API Key
echo "[5/6] 配置API Key..."
echo "请输入Deepseek API Key (直接回车跳过，稍后手动配置):"
read -s API_KEY
if [ ! -z "$API_KEY" ]; then
    ssh "$SERVER_USER@$SERVER_IP" << EOF
cd $REMOTE_DIR
# 使用jq或sed修改config.json
if command -v jq &> /dev/null; then
    jq '.ai.api_key = "$API_KEY"' config.json > config.json.tmp && mv config.json.tmp config.json
else
    sed -i 's/"api_key": ""/"api_key": "$API_KEY"/' config.json
fi
EOF
    echo "API Key已配置"
fi

# 创建Systemd服务
echo "[6/6] 创建Systemd服务..."
ssh "$SERVER_USER@$SERVER_IP" << EOF
cat > /etc/systemd/system/stock-mcp.service << 'SERVICE'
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
SERVICE

systemctl daemon-reload
systemctl enable stock-mcp
EOF

echo ""
echo "=========================================="
echo "  部署完成！"
echo "=========================================="
echo ""
echo "后续操作:"
echo ""
echo "1. 启动服务:"
echo "   ssh $SERVER_USER@$SERVER_IP 'systemctl start stock-mcp'"
echo ""
echo "2. 查看状态:"
echo "   ssh $SERVER_USER@$SERVER_IP 'systemctl status stock-mcp'"
echo ""
echo "3. 查看日志:"
echo "   ssh $SERVER_USER@$SERVER_IP 'tail -f $REMOTE_DIR/logs/mcp-server.log'"
echo ""
echo "4. 手动运行测试:"
echo "   ssh $SERVER_USER@$SERVER_IP"
echo "   cd $REMOTE_DIR"
echo "   ./start.sh"
echo ""
echo "5. Claude Desktop配置:"
echo "   编辑配置文件，添加:"
echo '   {'
echo '     "mcpServers": {'
echo '       "stock-analyzer": {'
echo '         "command": "ssh",'
echo '         "args": ['
echo '           "'$SERVER_USER@$SERVER_IP'",'
echo '           "/www/wwwroot/stock-analysis-mcp/venv/bin/python",'
echo '           "/www/wwwroot/stock-analysis-mcp/server.py"'
echo '         ]'
echo '       }'
echo '     }'
echo '   }'
echo ""

# 询问是否启动服务
read -p "是否立即启动服务？(y/n): " START_NOW
if [ "$START_NOW" = "y" ]; then
    echo "启动服务..."
    ssh "$SERVER_USER@$SERVER_IP" "systemctl start stock-mcp && sleep 2 && systemctl status stock-mcp"
fi
