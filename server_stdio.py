#!/usr/bin/env python3
"""
Stock Analysis MCP Server - stdio 模式（最可靠）
"""
import asyncio
import json
import logging
import sys
from typing import Optional, Dict, Any

import httpx
from mcp.server import Server
from mcp.types import Tool, TextContent

# 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("stock-mcp-stdio")

# 创建 MCP 服务器
app = Server("stock-analyzer")


class StockDataClient:
    """股票数据客户端"""

    def __init__(self, base_url: str = "https://date.590.net"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=120)

    async def get_stock_analysis(self, stock_code: str) -> Dict[str, Any]:
        try:
            url = f"{self.base_url}/api/generate"
            payload = {"stock_code": stock_code.strip()}
            logger.info(f"📊 请求: {stock_code}")
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            if data.get("success"):
                return {"success": True, "stock_code": data.get("stock_code"), "report": data.get("data")}
            return {"success": False, "error": data.get("error", "未知错误")}
        except Exception as e:
            logger.error(f"❌ 异常: {e}")
            return {"success": False, "error": str(e)}


stock_client: Optional[StockDataClient] = None


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="analyze_stock",
            description="股票分析",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_code": {"type": "string"}
                },
                "required": ["stock_code"]
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    global stock_client

    if not stock_client:
        stock_client = StockDataClient()

    if name == "analyze_stock":
        stock_code = arguments.get("stock_code", "").strip().lower()

        if not stock_code.startswith(("sh", "sz", "bj")):
            if stock_code.startswith(("0", "3")): stock_code = f"sz{stock_code}"
            elif stock_code.startswith(("6", "5")): stock_code = f"sh{stock_code}"
            elif stock_code.startswith(("8", "9")): stock_code = f"bj{stock_code}"

        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            return [TextContent(type="text", text=result["report"])]
        return [TextContent(type="text", text=f"❌ 失败: {result.get('error')}")]

    return [TextContent(type="text", text=f"未知: {name}")]


async def main():
    logger.info("🚀 MCP Server (stdio 模式) 启动")
    from mcp.server.stdio import stdio_server

    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
