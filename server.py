#!/usr/bin/env python3
"""
Stock Analysis MCP Server
股票分析MCP服务器 - 部署在193.112.101.212

功能：
1. 从date.590.net获取股票完整数据
2. 通过AI(Deepseek)分析生成报告
3. 返回结构化分析报告

部署：
- 服务器: 193.112.101.212 (或域名 mcp.590.net)
- 端口: 默认MCP stdio 或自定义端口
"""

import json
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import httpx
from mcp.server import Server
from mcp.server.fastmcp import FastMCP, Context
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("stock-mcp-server")

# 配置
CONFIG = {
    "data_source": "https://date.590.net",  # 数据源地址
    "ai_enabled": True,                      # 是否启用AI分析
    "ai_model": "deepseek-chat",            # AI模型
    "ai_api_key": "",                        # AI API Key (从环境变量读取)
    "request_timeout": 120,                  # 请求超时(秒)
}

# 创建MCP服务器
mcp = FastMCP(
    "stock-analyzer",
    instructions="""
    股票分析MCP服务器，提供专业的A股股票分析服务。

    使用方法:
    1. analyze_stock - 获取股票完整分析报告
    2. get_raw_stock_data - 获取股票原始数据
    3. quick_analysis - 快速股票点评

    数据源: date.590.net (Tushare Pro + 实时数据)
    """
)


class StockDataClient:
    """股票数据客户端"""

    def __init__(self, base_url: str = CONFIG["data_source"]):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=CONFIG["request_timeout"])

    async def get_stock_analysis(self, stock_code: str) -> Dict[str, Any]:
        """
        从date.590.net获取股票完整分析数据

        Args:
            stock_code: 股票代码，如"002679"、"sh600519"

        Returns:
            包含完整股票数据的字典
        """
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
                logger.info(f"成功获取 {stock_code} 数据，长度: {len(data.get('data', ''))}")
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

        except httpx.TimeoutException:
            logger.error(f"请求超时: {stock_code}")
            return {"success": False, "error": "请求超时，请稍后重试", "stock_code": stock_code}
        except Exception as e:
            logger.error(f"请求异常: {stock_code}, 错误: {str(e)}")
            return {"success": False, "error": f"请求失败: {str(e)}", "stock_code": stock_code}

    async def close(self):
        await self.client.aclose()


class AIAnalyzer:
    """AI分析器 - 使用Deepseek API"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or CONFIG.get("ai_api_key")
        self.model = CONFIG.get("ai_model", "deepseek-chat")
        self.client = httpx.AsyncClient(timeout=60)

    async def analyze(self, stock_data: Dict[str, Any]) -> str:
        """
        使用AI分析股票数据并生成报告

        Args:
            stock_data: 股票完整数据

        Returns:
            AI生成的分析报告
        """
        if not self.api_key:
            return "⚠️ AI分析未配置API Key，返回原始数据。"

        try:
            # 构建Prompt
            prompt = self._build_analysis_prompt(stock_data)

            # 调用Deepseek API
            response = await self.client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "你是一位专业的股票分析师，擅长技术分析、基本面分析和市场情绪分析。请基于提供的股票数据，给出专业、客观、有洞察力的分析报告。"
                        },
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 4000
                }
            )
            response.raise_for_status()

            result = response.json()
            analysis = result["choices"][0]["message"]["content"]

            return analysis

        except Exception as e:
            logger.error(f"AI分析失败: {str(e)}")
            return f"⚠️ AI分析失败: {str(e)}\n\n原始数据:\n{stock_data.get('report', '无数据')}"

    def _build_analysis_prompt(self, stock_data: Dict[str, Any]) -> str:
        """构建分析Prompt"""
        report = stock_data.get("report", "")
        stock_code = stock_data.get("stock_code", "")

        prompt = f"""请分析以下股票数据并生成专业分析报告：

股票代码: {stock_code}

【原始数据】
{report[:8000]}  # 限制数据长度，避免超出token限制

【分析要求】
1. **核心观点**: 用3-5句话概括股票的核心投资逻辑
2. **技术面分析**: 基于30日历史数据、DMI指标、筹码分布判断趋势
3. **资金面分析**: 分析资金流向、融资融券、龙虎榜数据
4. **基本面分析**: 评估盈利能力、成长性、财务健康度
5. **操作建议**: 给出明确的投资建议（买入/增持/中性/减持/卖出），并说明理由
6. **风险提示**: 列出主要风险点

请用中文输出，格式清晰，观点明确。"""

        return prompt

    async def close(self):
        await self.client.aclose()


# 全局客户端实例
stock_client: Optional[StockDataClient] = None
ai_analyzer: Optional[AIAnalyzer] = None


@mcp.tool()
async def analyze_stock(
    stock_code: str,
    use_ai: bool = True,
    ctx: Context = None
) -> str:
    """
    获取股票完整分析报告

    输入股票代码，获取包含实时数据、技术指标、基本面、资金面的完整分析报告。
    可选AI智能分析，生成专业投资建议。

    Args:
        stock_code: 股票代码，如"002679"、"sh600519"、"000001"
        use_ai: 是否使用AI生成分析报告，默认True

    Returns:
        股票分析报告（文本格式）

    Examples:
        - analyze_stock("002679") - 分析福建金森
        - analyze_stock("sh600519") - 分析贵州茅台
        - analyze_stock("300170", use_ai=False) - 只获取原始数据
    """
    global stock_client, ai_analyzer

    if ctx:
        await ctx.info(f"正在分析股票: {stock_code}")

    # 标准化股票代码（确保是字符串类型）
    stock_code = str(stock_code).strip().lower()
    if not stock_code.startswith(("sh", "sz", "bj")):
        # 自动添加前缀
        if stock_code.startswith(("0", "3")):
            stock_code = f"sz{stock_code}"
        elif stock_code.startswith(("6", "5")):
            stock_code = f"sh{stock_code}"
        elif stock_code.startswith(("8", "9")):
            stock_code = f"bj{stock_code}"

    # 获取股票数据
    if not stock_client:
        stock_client = StockDataClient()

    result = await stock_client.get_stock_analysis(stock_code)

    if not result["success"]:
        return f"❌ 获取数据失败: {result.get('error', '未知错误')}"

    if ctx:
        await ctx.info(f"数据获取成功，长度: {result['length']} 字符")

    # AI分析
    if use_ai and CONFIG["ai_enabled"]:
        if ctx:
            await ctx.info("正在进行AI分析...")

        if not ai_analyzer:
            ai_analyzer = AIAnalyzer()

        analysis = await ai_analyzer.analyze(result)
        return analysis
    else:
        # 返回原始数据
        return result["report"]


@mcp.tool()
async def get_raw_stock_data(stock_code: str, ctx: Context = None) -> str:
    """
    获取股票原始数据（不经过AI分析）

    获取完整的股票原始数据，包含：
    - 实时交易数据（价格、成交量、换手率等）
    - 30日历史数据
    - 技术指标（MACD、KDJ、RSI、多周期DMI等）
    - 筹码分布
    - 资金流向
    - 融资融券
    - 龙虎榜数据
    - 财务指标
    - 公告信息

    Args:
        stock_code: 股票代码，如"002679"、"sh600519"

    Returns:
        股票原始数据报告
    """
    global stock_client

    if ctx:
        await ctx.info(f"正在获取原始数据: {stock_code}")

    if not stock_client:
        stock_client = StockDataClient()

    # 确保 stock_code 是字符串类型
    stock_code = str(stock_code).strip()
    result = await stock_client.get_stock_analysis(stock_code)

    if result["success"]:
        return result["report"]
    else:
        return f"❌ 获取失败: {result.get('error')}"


@mcp.tool()
async def quick_analysis(stock_code: str, ctx: Context = None) -> str:
    """
    快速股票点评（一句话总结）

    快速获取股票的核心观点和投资建议。

    Args:
        stock_code: 股票代码

    Returns:
        简短的股票点评
    """
    global stock_client, ai_analyzer

    if not stock_client:
        stock_client = StockDataClient()

    if ctx:
        await ctx.info(f"快速分析: {stock_code}")

    # 确保 stock_code 是字符串类型
    stock_code = str(stock_code).strip()
    result = await stock_client.get_stock_analysis(stock_code)

    if not result["success"]:
        return f"❌ 获取失败: {result.get('error')}"

    # 提取关键数据生成简短点评
    report = result.get("report", "")

    # 提取股票名称
    stock_name = ""
    if "（" in report and "）" in report:
        stock_name = report.split("（")[0].replace("# ", "")

    # 提取实时价格
    current_price = "未知"
    change = "未知"

    lines = report.split("\n")
    for line in lines:
        if "当前价" in line:
            current_price = line.split("\t")[-1].replace("元", "")
        if "涨跌幅" in line and "%" in line:
            change = line.split("\t")[-1]

    return f"""【快速点评】{stock_name} ({stock_code})

💰 现价: {current_price}元，涨跌幅: {change}

📊 数据已获取，完整报告包含:
   - 30日历史数据
   - 多周期技术指标(DMI/MACD/KDJ/RSI)
   - 筹码分布分析
   - 资金流向数据
   - 融资融券信息
   - 龙虎榜数据
   - 财务指标分析

💡 建议: 使用 analyze_stock 工具获取AI深度分析报告
"""


@mcp.tool()
async def batch_analyze(
    stock_codes: str,
    ctx: Context = None
) -> str:
    """
    批量分析多只股票

    同时分析多只股票的概况。

    Args:
        stock_codes: 逗号分隔的股票代码，如"002679,600519,000001"

    Returns:
        批量分析结果
    """
    global stock_client

    # 确保所有股票代码都是字符串类型
    codes = [str(code).strip() for code in stock_codes.split(",")]

    if ctx:
        await ctx.info(f"批量分析 {len(codes)} 只股票")

    if not stock_client:
        stock_client = StockDataClient()

    results = []
    for i, code in enumerate(codes, 1):
        if ctx:
            await ctx.report_progress(i, len(codes))

        result = await stock_client.get_stock_analysis(code)

        if result["success"]:
            # 提取关键信息
            report = result["report"]
            lines = report.split("\n")
            name = lines[0].replace("# ", "").split("（")[0] if lines else code

            # 查找涨跌幅
            change = "未知"
            for line in lines:
                if "涨跌幅" in line and "%" in line:
                    change = line.split("\t")[-1]
                    break

            results.append(f"{i}. {name} ({code}): {change}")
        else:
            results.append(f"{i}. {code}: 获取失败")

    return "【批量分析结果】\n\n" + "\n".join(results)


# 生命周期管理
@asynccontextmanager
async def app_lifespan(server: Server) -> AsyncIterator[Dict]:
    """应用生命周期管理"""
    global stock_client, ai_analyzer

    logger.info("🚀 MCP服务器启动...")

    # 初始化客户端
    stock_client = StockDataClient()
    ai_analyzer = AIAnalyzer()

    yield {
        "stock_client": stock_client,
        "ai_analyzer": ai_analyzer
    }

    # 清理资源
    logger.info("🛑 MCP服务器关闭...")
    if stock_client:
        await stock_client.close()
    if ai_analyzer:
        await ai_analyzer.close()


mcp._ lifespan = app_lifespan


if __name__ == "__main__":
    # 运行MCP服务器 (stdio模式)
    logger.info("=" * 60)
    logger.info("Stock Analysis MCP Server")
    logger.info(f"数据源: {CONFIG['data_source']}")
    logger.info(f"AI分析: {'启用' if CONFIG['ai_enabled'] else '禁用'}")
    logger.info("=" * 60)

    mcp.run(transport='stdio')
