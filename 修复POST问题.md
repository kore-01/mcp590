# 修复 POST 请求失败问题

## 问题原因
`handle_post_message` 函数返回 None，导致 500 错误。

## 修复方案：使用 Mount 方式（最稳定）

在服务器上执行：

```bash
cd /www/wwwroot/stock-analysis-mcp

# 备份当前文件
cp server_sse.py server_sse_backup2.py

# 创建修复版
cat > server_sse.py << 'PYEOF'
#!/usr/bin/env python3
"""
Stock Analysis MCP Server - 使用 Mount 方式（最稳定）
"""

import json
import logging
from typing import Optional, Dict, Any

import httpx
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Mount, Route

# 导入AI分析模块
try:
    from ai_analyzer import AIAnalyzer, load_ai_config
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False

# 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("stock-mcp-sse")

# 加载 AI 配置
ai_config = load_ai_config("config.json") if AI_AVAILABLE else {}

# 初始化 AI 分析器
ai_analyzer = None
if AI_AVAILABLE and ai_config.get("enabled") and ai_config.get("api_key"):
    try:
        ai_analyzer = AIAnalyzer(ai_config)
        logger.info("✅ AI 分析器初始化成功")
    except Exception as e:
        logger.error(f"❌ AI 初始化失败: {e}")

# 创建 MCP 服务器
app = Server("stock-analyzer")


class StockDataClient:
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
    ai_status = "✅AI" if ai_analyzer else "⚠️无AI"
    return [
        Tool(
            name="analyze_stock",
            description=f"股票分析 {ai_status}",
            inputSchema={
                "type": "object",
                "properties": {
                    "stock_code": {"type": "string"},
                    "use_ai": {"type": "boolean", "default": True}
                },
                "required": ["stock_code"]
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    global stock_client, ai_analyzer

    if not stock_client:
        stock_client = StockDataClient()

    if name == "analyze_stock":
        stock_code = arguments.get("stock_code", "").strip().lower()
        use_ai = arguments.get("use_ai", True)

        if not stock_code.startswith(("sh", "sz", "bj")):
            if stock_code.startswith(("0", "3")): stock_code = f"sz{stock_code}"
            elif stock_code.startswith(("6", "5")): stock_code = f"sh{stock_code}"
            elif stock_code.startswith(("8", "9")): stock_code = f"bj{stock_code}"

        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            report = result["report"]

            if use_ai and ai_analyzer and AI_AVAILABLE:
                try:
                    logger.info(f"🤖 AI分析: {stock_code}")
                    ai_analysis = await ai_analyzer.analyze_stock(result)
                    final = f"""{report}
{'='*60}
🤖 AI智能分析（Kimi-for-coding）
{'='*60}
{ai_analysis}
{'='*60}
*免责声明：以上AI分析仅供参考，不构成投资建议。*
"""
                    return [TextContent(type="text", text=final)]
                except Exception as e:
                    logger.error(f"❌ AI失败: {e}")

            return [TextContent(type="text", text=report)]
        return [TextContent(type="text", text=f"❌ 失败: {result.get('error')}")]

    return [TextContent(type="text", text=f"未知: {name}")]


# 创建 SSE 传输
sse = SseServerTransport("/messages")


async def handle_sse(request):
    async with sse.connect_sse(
        request.scope, request.receive, request._send
    ) as streams:
        await app.run(streams[0], streams[1], app.create_initialization_options())


# 关键：使用 Mount 方式（最稳定）
starlette_app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Mount("/messages", app=sse.handle_post_message),
    ]
)

if __name__ == "__main__":
    import uvicorn
    logger.info("=" * 60)
    logger.info("🚀 MCP Server (Mount版)")
    logger.info(f"🤖 AI: {'✅' if ai_analyzer else '⚠️'}")
    logger.info("=" * 60)
    uvicorn.run(starlette_app, host="0.0.0.0", port=8081)
PYEOF

# 重启服务
systemctl restart stock-mcp

# 等待2秒
sleep 2

# 检查日志
journalctl -u stock-mcp -n 10
```

## 关键修改

**之前（有问题）**：
```python
Route("/messages", endpoint=handle_post_message, methods=["POST"]),
```

**修复后（稳定）**：
```python
Mount("/messages", app=sse.handle_post_message),
```

Mount 方式让 SseServerTransport 自己处理所有请求，更稳定。

## 测试

修复后执行：
```bash
curl https://mcp.590.net/sse
```

然后去 Claude Desktop 测试！
