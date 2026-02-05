# MCP 服务器集成 AI 分析

## 现状

date.590.net 返回的是完整数据报告，但缺少 AI 生成的分析结论。

## 方案：MCP 服务器增加 AI 分析层

### 1. 修改 config.json

```json
{
  "ai": {
    "enabled": true,
    "provider": "deepseek",
    "api_key": "your-deepseek-api-key",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "temperature": 0.7,
    "max_tokens": 4000
  }
}
```

### 2. 创建 ai_analyzer.py

```python
import json
import httpx
from typing import Optional, Dict, Any

class AIAnalyzer:
    def __init__(self, config: dict):
        self.enabled = config.get("enabled", False)
        self.api_key = config.get("api_key", "")
        self.base_url = config.get("base_url", "https://api.deepseek.com/v1")
        self.model = config.get("model", "deepseek-chat")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 4000)

    async def analyze_stock(self, stock_data: dict) -> str:
        """生成 AI 分析报告"""
        if not self.enabled or not self.api_key:
            return "AI 分析未启用"

        prompt = self._build_prompt(stock_data)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": self.SYSTEM_PROMPT},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": self.temperature,
                        "max_tokens": self.max_tokens
                    },
                    timeout=60
                )
                result = response.json()
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            return f"AI 分析失败: {str(e)}"

    def _build_prompt(self, data: dict) -> str:
        """构建分析提示词"""
        stock_code = data.get("stock_code", "")
        report = data.get("report", "")

        return f"""请基于以下股票数据，提供专业的投资分析：

股票代码: {stock_code}

数据报告:
{report[:8000] if len(report) > 8000 else report}

请提供:
1. 核心观点（看多/看空/中性，简要理由）
2. 技术面分析（趋势、支撑压力、关键指标解读）
3. 资金面分析（主力资金动向、筹码分布）
4. 短期操作策略（1-3天）
5. 中期投资策略（1-3个月）
6. 目标价区间
7. 风险提示

要求:
- 基于数据说话，不臆测
- 明确给出投资评级
- 风险提示要具体
"""

    SYSTEM_PROMPT = """你是资深证券分析师，具备以下专业能力：
1. 技术分析：精通缠论、波浪理论、量价关系
2. 基本面分析：财务指标解读、行业对比
3. 资金面分析：主力动向、筹码分布、龙虎榜解读
4. 风险管理：止损止盈设置、仓位控制

分析风格：专业、客观、数据驱动、风险提示优先。"""
```

### 3. 修改 server_sse.py

```python
# 在文件顶部导入
from ai_analyzer import AIAnalyzer

# 初始化 AI 分析器
ai_analyzer = None
if CONFIG.get("ai", {}).get("enabled"):
    ai_analyzer = AIAnalyzer(CONFIG["ai"])

# 修改 analyze_stock 工具
@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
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

            # 如果启用 AI，添加 AI 分析
            if use_ai and ai_analyzer:
                ai_analysis = await ai_analyzer.analyze_stock(result)
                final_report = f"""{report}

{'='*60}
🤖 AI 智能分析
{'='*60}

{ai_analysis}
"""
                return [TextContent(type="text", text=final_report)]

            return [TextContent(type="text", text=report)]
        else:
            return [TextContent(type="text", text=f"❌ 获取失败: {result.get('error')}")]

    # ... 其他工具保持不变
```

### 4. 安装依赖

```bash
cd /www/wwwroot/stock-analysis-mcp
source venv/bin/activate
pip install httpx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 5. 配置 API Key

编辑 `config.json`，填入你的 Deepseek API Key。

### 6. 重启服务

```bash
systemctl restart stock-mcp
```

---

## API Key 获取

### 方案 A：Deepseek 官方
- 网址: https://platform.deepseek.com
- 注册获取 API Key
- 价格: 相对便宜

### 方案 B：火山引擎（stock_analysis 在用）
- 网址: https://www.volcengine.com
- 使用豆包大模型或 Deepseek
- 需要实名认证

### 方案 C：其他平台
- OpenAI (GPT-4)
- 阿里云 (通义千问)
- 百度 (文心一言)

---

## 注意事项

1. **API 费用**: AI 分析会消耗 Token，产生费用
2. **响应时间**: AI 分析需要 5-15 秒，比纯数据慢
3. **可选功能**: 可以添加 `use_ai` 参数，让用户选择是否使用 AI 分析
4. **降级处理**: AI 失败时返回原始数据，不影响使用
