#!/usr/bin/env python3
"""
Stock Analysis MCP Server - 极简稳定版
"""
import logging
import sys
from typing import Optional, Dict, Any

import httpx
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route

# 日志到stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("stock-mcp")

app = Server("stock-analyzer")

class StockClient:
    def __init__(self, base_url: str = "https://date.590.net"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60)

    async def analyze(self, code: str) -> Dict[str, Any]:
        try:
            url = f"{self.base_url}/api/generate"
            response = await self.client.post(url, json={"stock_code": code})
            data = response.json()
            if data.get("success"):
                return {"success": True, "report": data.get("data", "")}
            return {"success": False, "error": data.get("error", "获取失败")}
        except Exception as e:
            return {"success": False, "error": str(e)}

client: Optional[StockClient] = None

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [Tool(
        name="analyze_stock",
        description="分析股票",
        inputSchema={
            "type": "object",
            "properties": {"stock_code": {"type": "string", "description": "股票代码如002679"}},
            "required": ["stock_code"]
        }
    )]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    global client
    if not client:
        client = StockClient()

    if name == "analyze_stock":
        code = arguments.get("stock_code", "").strip().lower()
        if not code.startswith(("sh", "sz", "bj")):
            if code.startswith(("0", "3")): code = f"sz{code}"
            elif code.startswith(("6", "5")): code = f"sh{code}"
            elif code.startswith(("8", "9")): code = f"bj{code}"

        result = await client.analyze(code)
        if result["success"]:
            return [TextContent(type="text", text=result["report"])]
        return [TextContent(type="text", text=f"错误: {result['error']}")]

    return [TextContent(type="text", text=f"未知: {name}")]

# ===== 核心配置 =====
sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await app.run(streams[0], streams[1], app.create_initialization_options())

# 关键：直接用Route处理POST，不读取body，直接转发给transport
async def handle_post(request):
    return await sse.handle_post_message(request.scope, request.receive, request._send)

starlette_app = Starlette(
    debug=False,  # 关闭debug
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages", endpoint=handle_post, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 MCP Server on port 8081")
    uvicorn.run(starlette_app, host="0.0.0.0", port=8081)
