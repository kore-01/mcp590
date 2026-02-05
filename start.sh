#!/bin/bash
# 股票分析MCP服务器 - Linux启动脚本

echo "=========================================="
echo "  股票分析MCP服务器 - 启动脚本"
echo "=========================================="
echo ""

# 检查虚拟环境
if [ ! -f "venv/bin/activate" ]; then
    echo "[错误] 虚拟环境不存在，请先运行 ./install.sh"
    exit 1
fi

echo "[1/2] 激活虚拟环境..."
source venv/bin/activate

echo "[2/2] 启动MCP服务器..."
echo "服务器类型: stdio (标准输入输出)"
echo "数据源: https://date.590.net"
echo ""
echo "按 Ctrl+C 停止服务器"
echo "=========================================="

python3 server.py
