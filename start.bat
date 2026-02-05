@echo off
chcp 65001 >nul
echo ==========================================
echo  股票分析MCP服务器 - 启动脚本
echo ==========================================
echo.

REM 检查虚拟环境
if not exist venv\Scripts\activate.bat (
    echo [错误] 虚拟环境不存在，请先运行 install.bat
    exit /b 1
)

echo [1/2] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [2/2] 启动MCP服务器...
echo 服务器类型: stdio (标准输入输出)
echo 数据源: https://date.590.net
echo.
echo 按 Ctrl+C 停止服务器
echo ==========================================

python server.py

if errorlevel 1 (
    echo.
    echo [错误] 服务器异常退出
    pause
)
