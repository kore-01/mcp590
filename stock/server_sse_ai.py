#!/usr/bin/env python3
"""
Stock Analysis MCP Server - SSE Mode with AI Analysis
股票分析MCP服务器 - 支持AI智能分析
"""

import json
import logging
from typing import Optional, Dict, Any

import httpx
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route

# 导入AI分析模块
from ai_analyzer import AIAnalyzer, load_ai_config

# 配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("stock-mcp-sse")

# 加载配置
CONFIG = {
    "data_source": "https://date.590.net",
    "ai_enabled": True,
    "ai_model": "kimi-for-coding",
    "ai_api_key": "",
    "request_timeout": 120,
}

# 初始化AI分析器
ai_analyzer: Optional[AIAnalyzer] = None

def init_ai_analyzer():
    """初始化AI分析器"""
    global ai_analyzer
    try:
        ai_config = load_ai_config("config.json")
        if ai_config.get("enabled") and ai_config.get("api_key"):
            ai_analyzer = AIAnalyzer(ai_config)
            logger.info("AI分析器初始化成功")
        else:
            logger.warning("AI分析未启用或API Key未配置")
    except Exception as e:
        logger.error(f"AI分析器初始化失败: {e}")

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
            description="获取股票完整分析报告（含AI智能分析），包含实时数据、技术指标、基本面、资金面分析",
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
            description="获取股票原始数据（不含AI分析），包含30日历史、技术指标、筹码分布等",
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
            description="快速股票点评（一句话总结）",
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
    global stock_client, ai_analyzer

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

        # 获取数据
        result = await stock_client.get_stock_analysis(stock_code)

        if result["success"]:
            report = result["report"]

            # 如果启用AI，添加AI分析
            if use_ai and ai_analyzer:
                try:
                    logger.info(f"正在生成AI分析: {stock_code}")
                    ai_analysis = await ai_analyzer.analyze_stock(result)
                    final_report = f"""{report}

{'='*60}
🤖 AI智能分析（Kimi-for-coding）
{'='*60}

{ai_analysis}

{'='*60}
*免责声明：以上AI分析仅供参考，不构成投资建议。股市有风险，入市需谨慎。*
"""
                    return [TextContent(type="text", text=final_report)]
                except Exception as e:
                    logger.error(f"AI分析失败: {e}")
                    # AI失败时返回原始数据
                    return [TextContent(type="text", text=report)]

            return [TextContent(type="text", text=report)]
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

            return [TextContent(type="text", text=f"【快速点评】{name} ({stock_code})\n\n数据已获取，请使用 analyze_stock 获取完整分析（含AI智能分析）。")]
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


async def handle_post_message(request):
    """处理POST消息"""
    return await sse.handle_post_message(request.scope, request.receive, request._send)


# 创建Starlette应用
starlette_app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages", endpoint=handle_post_message, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn

    # 初始化AI分析器
    init_ai_analyzer()

    logger.info("=" * 60)
    logger.info("Stock Analysis MCP Server (SSE Mode with AI)")
    logger.info(f"数据源: {CONFIG['data_source']}")
    logger.info(f"AI分析: {'已启用' if ai_analyzer else '未启用'}")
    logger.info("监听: http://0.0.0.0:8081")
    logger.info("=" * 60)

    uvicorn.run(starlette_app, host="0.0.0.0", port=8081)
