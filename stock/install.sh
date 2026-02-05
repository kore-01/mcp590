#!/bin/bash
# 股票分析MCP服务器 - Linux安装脚本

set -e

echo "=========================================="
echo "  股票分析MCP服务器 - 安装脚本"
echo "=========================================="
echo ""

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到Python3，请先安装Python 3.10+"
    exit 1
fi

echo "[1/5] 创建虚拟环境..."
python3 -m venv venv

echo "[2/5] 激活虚拟环境..."
source venv/bin/activate

echo "[3/5] 安装依赖..."
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "[4/5] 创建日志目录..."
mkdir -p logs

echo "[5/5] 设置权限..."
chmod +x start.sh

echo ""
echo "=========================================="
echo "  安装完成！"
echo "=========================================="
echo ""
echo "使用方法:"
echo "  1. 配置 config.json 中的AI API Key"
echo "  2. 运行 ./start.sh 启动服务器"
echo "  3. 在Claude Desktop中添加配置"
echo ""
