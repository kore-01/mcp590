#!/bin/bash

# 定义路径
SERVICE_FILE="/etc/systemd/system/stock-mcp.service"
PROJECT_DIR="/www/wwwroot/stock-analysis-mcp"
VENV_PIP="$PROJECT_DIR/venv/bin/pip"

echo "==================================================="
echo "  升级 Stock MCP 服务到 Streamable 模式"
echo "==================================================="

# 1. 确保 venv 存在
if [ ! -f "$VENV_PIP" ]; then
    echo "[警告] 未找到虚拟环境 pip ($VENV_PIP)，尝试使用系统 python3..."
    VENV_PIP="pip3"
fi

# 2. 安装/更新依赖 (确保 CORS 和 Uvicorn 支持)
echo "[1/3] 更新 Python 依赖..."
"$VENV_PIP" install "mcp>=1.0.0" "starlette>=0.37.0" "uvicorn>=0.27.0" httpx > /dev/null
if [ $? -eq 0 ]; then
    echo "  -> 依赖安装成功"
else
    echo "  -> 依赖安装可能有误，请检查"
fi

# 3. 更新 Service 文件
echo "[2/3] 更新系统服务配置..."
# 将当前目录下的 stock-mcp.service 复制到系统目录
# 假设脚本运行在项目目录下
cp stock-mcp.service "$SERVICE_FILE"
# 重新加载配置
systemctl daemon-reload

# 4. 重启服务
echo "[3/3] 重启服务..."
systemctl restart stock-mcp
systemctl status stock-mcp --no-pager

echo ""
echo "==================================================="
echo "  ✅ 升级完成！"
echo "  服务已重启，现在支持 Streamable HTTP 模式"
echo "==================================================="
