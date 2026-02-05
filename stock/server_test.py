#!/usr/bin/env python3
"""
测试用的最简单 MCP 服务器
"""
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route, Mount
import uvicorn

app = Server("test-server")

@app.list_tools()
async def list_tools():
    return [Tool(name="test", description="测试工具", inputSchema={"type": "object"})]

@app.call_tool()
async def call_tool(name, arguments):
    return [TextContent(type="text", text=f"测试成功: {name}")]

sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await app.run(streams[0], streams[1], app.create_initialization_options())

starlette_app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Mount("/messages", app=sse.handle_post_message),
    ]
)

if __name__ == "__main__":
    print("🚀 测试服务器启动在 http://0.0.0.0:8081")
    uvicorn.run(starlette_app, host="0.0.0.0", port=8081)
