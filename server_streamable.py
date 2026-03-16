#!/usr/bin/env python3
"""
Stock Analysis MCP Server - Streamable HTTP Mode
股票分析MCP服务器 - Streamable HTTP 模式 (SSE + CORS + Cloud Native)
适合：Web客户端、云原生环境、Nginx反代环境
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
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Route
from starlette.requests import Request
from starlette.responses import Response

# 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("stock-mcp-streamable")

CONFIG = {
    "data_source": "https://date.590.net",
    "ai_enabled": True,
    "ai_model": "deepseek-chat",
    "ai_api_key": "",
    "request_timeout": 120,
}

# 创建MCP服务器
app = Server("stock-analyzer-streamable")


class StockDataClient:
    """股票数据客户端"""

    def __init__(self, base_url: str = CONFIG["data_source"]):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=CONFIG["request_timeout"])

    async def get_stock_analysis(self, stock_code: str) -> Dict[str, Any]:
        """从date.590.net获取股票完整分析数据"""
        try:
            url = f"{self.base_url}/api/generate"
            # 确保 stock_code 是字符串类型
            stock_code = str(stock_code).strip()
            payload = {"stock_code": stock_code}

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

        # 标准化股票代码（确保是字符串类型）
        stock_code = str(stock_code).strip().lower()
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
        # 确保 stock_code 是字符串类型
        stock_code = str(stock_code).strip()
        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            return [TextContent(type="text", text=result["report"])]
        else:
            return [TextContent(type="text", text=f"❌ 获取失败: {result.get('error')}")]

    elif name == "quick_analysis":
        stock_code = arguments.get("stock_code", "")
        # 确保 stock_code 是字符串类型
        stock_code = str(stock_code).strip()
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
        # 确保所有股票代码都是字符串类型
        codes = [str(code).strip() for code in stock_codes.split(",")]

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
    """处理SSE连接 - 针对Streamable模式优化"""
    logger.info("新的SSE连接请求...")
    async with sse.connect_sse(
        request.scope, request.receive, request._send
    ) as streams:
        logger.info("SSE连接建立成功 - Streamable信道就绪")
        await app.run(
            streams[0], streams[1], app.create_initialization_options()
        )


async def handle_messages(request: Request):
    """处理POST消息 - JSON-RPC over HTTP"""
    # body = await request.body()
    # logger.info(f"收到指令消息: {len(body)} 字节")

    # 使用SseServerTransport的处理方法
    response = await sse.handle_post_message(request.scope, request.receive, request._send)
    return response

# 配置中间件 - CORS 是 Streamable HTTP 在浏览器环境运行的关键
middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 允许所有来源，生产环境可具体指定
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
]

# 创建Starlette应用
starlette_app = Starlette(
    debug=True,
    middleware=middleware,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages", endpoint=handle_messages, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn
    import sys

    # 允许通过命令行参数指定端口
    port = 8081
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    logger.info("=" * 70)
    logger.info("Stock Analysis MCP Server - Streamable HTTP Mode 🚀")
    logger.info("功能特性:")
    logger.info("  ✅ SSE (Server-Sent Events) - 实时流式传输")
    logger.info("  ✅ CORS (Cross-Origin)      - 全域访问支持")
    logger.info("  ✅ Cloud Native             - 云环境/Nginx适配")
    logger.info("-" * 70)
    logger.info(f"数据源: {CONFIG['data_source']}")
    logger.info(f"监听地址: http://0.0.0.0:{port}")
    logger.info(f"SSE接入点: http://0.0.0.0:{port}/sse")
    logger.info("=" * 70)

    # 禁用 access_log 以提高高并发下的性能，Streamable 模式通常不需要记录每个心跳
    uvicorn.run(starlette_app, host="0.0.0.0", port=port, log_level="info")
