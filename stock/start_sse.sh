#!/bin/bash
# 股票分析MCP服务器 - SSE模式启动脚本

echo "=========================================="
echo "  股票分析MCP服务器 - SSE模式"
echo "=========================================="
echo ""

# 检查虚拟环境
if [ ! -f "venv/bin/activate" ]; then
    echo "[错误] 虚拟环境不存在，请先运行 ./install.sh"
    exit 1
fi

echo "[1/2] 激活虚拟环境..."
source venv/bin/activate

echo "[2/2] 启动MCP服务器 (SSE模式)..."
echo "服务器类型: SSE (Server-Sent Events)"
echo "数据源: https://date.590.net"
echo "监听地址: http://0.0.0.0:8081"
echo ""
echo "Claude Desktop配置:"
echo '  {'
echo '    "mcpServers": {'
echo '      "stock-analyzer": {'
echo '        "url": "http://193.112.101.212:8081/sse"'
echo '      }'
echo '    }'
echo '  }'
echo ""
echo "按 Ctrl+C 停止服务器"
echo "=========================================="

python3 server_sse.py
