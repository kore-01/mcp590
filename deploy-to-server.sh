#!/bin/bash
# MCP 服务器一键部署脚本
# 在服务器上运行此脚本

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

REMOTE_DIR="/www/wwwroot/stock-analysis-mcp"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  MCP 服务器 - 服务器端部署脚本${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# 检查 root 权限
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}[错误] 请使用 root 权限运行${NC}"
    exit 1
fi

# 检查 Python3
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}[警告] 安装 Python3...${NC}"
    apt update && apt install -y python3 python3-venv python3-pip
fi

# 创建目录
echo -e "${GREEN}[1/6] 创建项目目录...${NC}"
mkdir -p $REMOTE_DIR
mkdir -p $REMOTE_DIR/logs
cd $REMOTE_DIR

# 创建虚拟环境
echo -e "${GREEN}[2/6] 创建虚拟环境...${NC}"
python3 -m venv venv
source venv/bin/activate

# 安装依赖
echo -e "${GREEN}[3/6] 安装依赖...${NC}"
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install mcp>=1.0.0 httpx>=0.27.0 starlette>=0.37.0 uvicorn>=0.27.0 -i https://pypi.tuna.tsinghua.edu.cn/simple

echo -e "${GREEN}[4/6] 创建配置文件...${NC}"
cat > config.json << 'EOF'
{
  "server": {
    "name": "stock-analyzer",
    "version": "1.0.0",
    "description": "股票分析MCP服务器",
    "host": "0.0.0.0",
    "port": 8081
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

echo -e "${GREEN}[5/6] 创建 server_sse.py...${NC}"
cat > server_sse.py << 'EOF'
#!/usr/bin/env python3
"""
Stock Analysis MCP Server - SSE Mode
股票分析MCP服务器 - Server-Sent Events 模式
"""

import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any

import httpx
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route

# 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("stock-mcp-sse")

CONFIG = {
    "data_source": "https://date.590.net",
    "ai_enabled": True,
    "ai_model": "deepseek-chat",
    "ai_api_key": "",
    "request_timeout": 120,
}

# 创建MCP服务器
app = Server("stock-analyzer")


class StockDataClient:
    """股票数据客户端"""

    def __init__(self, base_url: str = CONFIG["data_source"]):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=CONFIG["request_timeout"])

    async def get_stock_analysis(self, stock_code: str) -> Dict[str, Any]:
        """从date.590.net获取股票完整分析数据"""
        try:
            url = f"{self.base_url}/api/generate"
            payload = {"stock_code": stock_code.strip()}

            logger.info(f"请求股票数据: {stock_code} -> {url}")

            response = await self.client.post(url, json=payload)
            response.raise_for_status()

            data = response.json()

            if data.get("success"):
                logger.info(f"成功获取 {stock_code} 数据")
                return {
                    "success": True,
                    "stock_code": data.get("stock_code"),
                    "timestamp": data.get("timestamp"),
                    "report": data.get("data"),
                    "length": data.get("length", 0)
                }
            else:
                return {
                    "success": False,
                    "error": data.get("error", "未知错误"),
                    "stock_code": stock_code
                }

        except Exception as e:
            logger.error(f"请求异常: {stock_code}, 错误: {str(e)}")
            return {"success": False, "error": f"请求失败: {str(e)}", "stock_code": stock_code}

    async def close(self):
        await self.client.aclose()


# 全局客户端
stock_client: Optional[StockDataClient] = None


@app.list_tools()
async def list_tools() -> list[Tool]:
    """列出可用工具"""
    return [
        Tool(
            name="analyze_stock",
            description="获取股票完整分析报告，包含实时数据、技术指标、基本面、资金面分析",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_code": {
                        "type": "string",
                        "description": "股票代码，如002679、sh600519"
                    },
                    "use_ai": {
                        "type": "boolean",
                        "description": "是否使用AI生成分析报告",
                        "default": True
                    }
                },
                "required": ["stock_code"]
            }
        ),
        Tool(
            name="get_raw_stock_data",
            description="获取股票原始数据，包含30日历史、技术指标、筹码分布等",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_code": {
                        "type": "string",
                        "description": "股票代码"
                    }
                },
                "required": ["stock_code"]
            }
        ),
        Tool(
            name="quick_analysis",
            description="快速股票点评，一句话总结",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_code": {
                        "type": "string",
                        "description": "股票代码"
                    }
                },
                "required": ["stock_code"]
            }
        ),
        Tool(
            name="batch_analyze",
            description="批量分析多只股票",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_codes": {
                        "type": "string",
                        "description": "逗号分隔的股票代码，如002679,600519,000001"
                    }
                },
                "required": ["stock_codes"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """调用工具"""
    global stock_client

    if not stock_client:
        stock_client = StockDataClient()

    if name == "analyze_stock":
        stock_code = arguments.get("stock_code", "")
        use_ai = arguments.get("use_ai", True)

        # 标准化股票代码
        stock_code = stock_code.strip().lower()
        if not stock_code.startswith(("sh", "sz", "bj")):
            if stock_code.startswith(("0", "3")):
                stock_code = f"sz{stock_code}"
            elif stock_code.startswith(("6", "5")):
                stock_code = f"sh{stock_code}"
            elif stock_code.startswith(("8", "9")):
                stock_code = f"bj{stock_code}"

        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            return [TextContent(type="text", text=result["report"])]
        else:
            return [TextContent(type="text", text=f"❌ 获取失败: {result.get('error')}")]

    elif name == "get_raw_stock_data":
        stock_code = arguments.get("stock_code", "")
        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            return [TextContent(type="text", text=result["report"])]
        else:
            return [TextContent(type="text", text=f"❌ 获取失败: {result.get('error')}")]

    elif name == "quick_analysis":
        stock_code = arguments.get("stock_code", "")
        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            report = result["report"]
            lines = report.split("\n")
            name = lines[0].replace("# ", "").split("（")[0] if lines else stock_code

            return [TextContent(type="text", text=f"【快速点评】{name} ({stock_code})\n\n数据已获取，请使用 analyze_stock 获取完整分析。")]
        else:
            return [TextContent(type="text", text=f"❌ 获取失败: {result.get('error')}")]

    elif name == "batch_analyze":
        stock_codes = arguments.get("stock_codes", "")
        codes = [code.strip() for code in stock_codes.split(",")]

        results = []
        for i, code in enumerate(codes, 1):
            result = await stock_client.get_stock_analysis(code)
            if result["success"]:
                results.append(f"{i}. {code}: 数据已获取")
            else:
                results.append(f"{i}. {code}: 获取失败")

        return [TextContent(type="text", text="【批量分析结果】\n\n" + "\n".join(results))]

    else:
        return [TextContent(type="text", text=f"未知工具: {name}")]


# 创建SSE传输
sse = SseServerTransport("/messages")


async def handle_sse(request):
    """处理SSE连接"""
    async with sse.connect_sse(
        request.scope, request.receive, request._send
    ) as streams:
        await app.run(
            streams[0], streams[1], app.create_initialization_options()
        )


# 创建Starlette应用
starlette_app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages", endpoint=sse.handle_post_message, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn

    logger.info("=" * 60)
    logger.info("Stock Analysis MCP Server (SSE Mode)")
    logger.info(f"数据源: {CONFIG['data_source']}")
    logger.info("监听: http://0.0.0.0:8081")
    logger.info("=" * 60)

    uvicorn.run(starlette_app, host="0.0.0.0", port=8081)
EOF

echo -e "${GREEN}[6/6] 创建启动脚本...${NC}"
cat > start.sh << 'EOF'
#!/bin/bash
cd /www/wwwroot/stock-analysis-mcp
source venv/bin/activate
python server_sse.py
EOF
chmod +x start.sh

# 启动服务
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  部署完成！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "启动命令:"
echo "  cd $REMOTE_DIR && ./start.sh"
echo ""
echo "或后台运行:"
echo "  cd $REMOTE_DIR && nohup ./start.sh > logs/server.log 2>&1 &"
echo ""

read -p "是否立即启动服务? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    nohup ./start.sh > logs/server.log 2>&1 &
    sleep 2
    echo ""
    echo "服务状态:"
    netstat -tulpn | grep 8081 || echo "请检查日志: tail -f logs/server.log"
fi
