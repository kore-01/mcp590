@echo off
chcp 65001 >nul
echo ==========================================
echo  股票分析MCP服务器 - 安装脚本
echo ==========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.10+
    exit /b 1
)

echo [1/4] 创建虚拟环境...
python -m venv venv
if errorlevel 1 (
    echo [错误] 创建虚拟环境失败
    exit /b 1
)

echo [2/4] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [3/4] 安装依赖...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo [错误] 安装依赖失败
    exit /b 1
)

echo [4/4] 创建日志目录...
if not exist logs mkdir logs

echo.
echo ==========================================
echo  安装完成！
echo ==========================================
echo.
echo 使用方法:
echo   1. 配置 config.json 中的AI API Key
echo   2. 运行 start.bat 启动服务器
echo   3. 在Claude Desktop中添加配置
echo.
pause
