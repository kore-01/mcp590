@echo off
setlocal

echo ===================================================
echo [Stock Analysis MCP] 正在启动 Streamable HTTP 模式...
echo ===================================================
echo.

:: 检查 Python 环境
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 python，请确保已安装 Python 3.10+
    pause
    exit /b 1
)

:: 检查依赖
echo [1/2] 检查依赖项...
python -c "import starlette, uvicorn, mcp" >nul 2>nul
if %errorlevel% neq 0 (
    echo [提示] 正在安装必要依赖...
    pip install "mcp>=1.0.0" "starlette>=0.37.0" "uvicorn>=0.27.0" httpx
) else (
    echo [成功] 依赖检查通过
)

echo.
echo [2/2] 启动服务器...
echo ---------------------------------------------------
echo  服务端点: http://localhost:8081/sse
echo  模式: Streamable HTTP (CORS Enabled)
echo ---------------------------------------------------
echo.

python server_streamable.py

if %errorlevel% neq 0 (
    echo.
    echo [错误] 服务器异常退出
    pause
)
