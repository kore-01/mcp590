#!/usr/bin/env python3
"""
AI 分析模块 - 支持 Kimi-for-coding 模型
用于 MCP 服务器的股票分析 AI 层
"""

import json
import httpx
import gzip
from typing import Optional, Dict, Any


class AIAnalyzer:
    """AI 股票分析器"""

    # Kimi-for-coding 必需请求头（完整版，缺少会导致 403）
    KIMI_HEADERS = {
        "accept": "application/json",
        "accept-language": "*",
        "http-referer": "https://github.com/RooVetGit/Roo-Cline",
        "sec-fetch-mode": "cors",
        "user-agent": "RooCode/3.31.0",
        "x-stainless-arch": "x64",
        "x-stainless-lang": "js",
        "x-stainless-os": "Windows",
        "x-stainless-package-version": "5.12.2",
        "x-stainless-retry-count": "0",
        "x-stainless-runtime": "node",
        "x-stainless-runtime-version": "v22.19.0",
        "x-title": "Roo Code"
    }

    # 系统提示词
    SYSTEM_PROMPT = """你是资深证券分析师，具备以下专业能力：

1. 技术分析能力：
   - 精通缠论、波浪理论、道氏理论
   - 擅长量价关系分析
   - 掌握多周期技术指标协同分析

2. 基本面分析能力：
   - 财务指标深度解读
   - 行业对比分析
   - 成长性评估

3. 资金面分析能力：
   - 主力资金动向识别
   - 筹码分布解读
   - 龙虎榜数据分析

4. 风险管理能力：
   - 止损止盈策略
   - 仓位控制建议
   - 风险提示

分析风格：专业、客观、数据驱动、风险提示优先。
你必须基于提供的数据进行分析，不臆测未给出的信息。"""

    def __init__(self, config: dict):
        self.enabled = config.get("enabled", False)
        self.provider = config.get("provider", "kimi")
        self.api_key = config.get("api_key", "")
        # 强制使用 Kimi coding API 地址，必须包含 /coding 路径
        base = config.get("base_url", "https://api.kimi.com/coding/v1")
        if "/coding" not in base:
            base = "https://api.kimi.com/coding/v1"
        self.base_url = base
        self.model = config.get("model", "kimi-for-coding")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 4000)

    async def analyze_stock(self, stock_data: dict) -> str:
        """生成 AI 股票分析报告"""
        if not self.enabled or not self.api_key:
            return "AI 分析未启用（请在 config.json 中配置 API Key）"

        prompt = self._build_prompt(stock_data)

        try:
            if self.provider == "kimi":
                return await self._call_kimi(prompt)
            else:
                return await self._call_openai_compatible(prompt)
        except Exception as e:
            return f"AI 分析失败: {str(e)}"

    async def _call_kimi(self, prompt: str) -> str:
        """调用 Kimi-for-coding API"""
        headers = {
            **self.KIMI_HEADERS,
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]

    async def _call_openai_compatible(self, prompt: str) -> str:
        """调用 OpenAI 兼容 API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]

    def _build_prompt(self, data: dict) -> str:
        """构建分析提示词"""
        stock_code = data.get("stock_code", "")
        report = data.get("report", "")

        # 截取报告前 6000 字符，避免超出 token 限制
        report_summary = report[:6000] if len(report) > 6000 else report

        return f"""请基于以下股票数据，提供专业的投资分析报告。

## 股票代码
{stock_code}

## 完整数据报告
{report_summary}

## 分析要求

请提供以下分析内容：

### 一、核心观点（必须明确）
- 投资评级：强烈看多 / 看多 / 中性 / 看空 / 强烈看空
- 核心理由（3-5点）
- 适合投资者类型（短线/中线/长线）

### 二、技术面分析
- 趋势判断（上涨/下跌/震荡）
- 关键支撑位和压力位
- 技术指标解读（MACD、KDJ、DMI等）
- 量价关系分析

### 三、资金面分析
- 主力资金动向判断
- 筹码分布解读
- 资金流向趋势

### 四、操作策略
**短期策略（1-5天）：**
- 操作建议（买入/持有/减仓/卖出）
- 入场价位区间
- 止损位设置

**中期策略（1-3个月）：**
- 目标价区间
- 上涨空间测算
- 关键观察点

### 五、风险提示
- 主要风险因素
- 需要关注的事件/数据
- 风险等级（高/中/低）

## 输出格式
使用 Markdown 格式，层次分明，重点突出。避免使用表格，使用列表和段落。"""


# 配置加载函数
def load_ai_config(config_path: str = "config.json") -> dict:
    """加载 AI 配置"""
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            return config.get("ai", {"enabled": False})
    except Exception:
        return {"enabled": False}
