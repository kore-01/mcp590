# MCP 服务器集成 AI 分析方案

## 一、现有 stock_analysis 项目 AI 分析实现

### 1. 使用的 AI 模型

| 项目 | 配置 |
|------|------|
| **模型** | Deepseek (火山引擎) |
| **具体模型** | `bot-20250220143551-jc9bt` |
| **API 方式** | OpenAI SDK |
| **Base URL** | `https://ark.cn-beijing.volces.com/api/v3/bots/` |
| **API Key** | `120b1d9a-ef36-4948-a6b2-5fe1e9201b23` |
| **温度** | 1.0 |

### 2. 核心代码位置

**文件**: `D:\ai\stock_analysis\Deepseek.py`

```python
from openai import OpenAI

class DeepseekAnalyzer:
    def __init__(self):
        self.client = OpenAI(
            api_key="120b1d9a-ef36-4948-a6b2-5fe1e9201b23",
            base_url="https://ark.cn-beijing.volces.com/api/v3/bots/"
        )

    def analyze(self, prompt):
        response = self.client.chat.completions.create(
            model="bot-20250220143551-jc9bt",
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=1.0,
            stream=False
        )
        return response.choices[0].message.content
```

### 3. 提示词组织方式

**系统提示词（System Prompt）** 包含：
- 角色定义：专业金融分析师
- 专家模拟分析：
  - 李彪（缠论）：中枢、背驰、买卖点
  - 徐翔：量价关系、大单监控
  - 但斌：长中短期趋势
  - 林园：产业周期
  - 王亚伟：事件驱动分析
- 技术指标体系：缠论、威科夫、订单流、周期分析
- 结论输出格式

**用户提示词（User Prompt）** 包含：
- 实时交易数据
- 市场概况（大盘指数）
- 板块表现
- 实时新闻动态
- 市场情绪指标
- 四大维度数据（基本面、筹码、交易、宏观）
- 历史技术指标（MA、MACD、KDJ、RSI、DMI 等）
- Tushare Pro 高级数据（筹码、九转、资金流向等）

---

## 二、MCP 服务器集成 AI 分析方案

### 方案 A：直接集成（推荐）

在 MCP 服务器中直接调用 Deepseek API 进行 AI 分析。

**优点**:
- 响应速度快（本地分析）
- 不依赖 date.590.net 的 AI 功能
- 可自定义提示词

**缺点**:
- 需要配置 API Key
- 增加服务器成本

### 方案 B：使用 date.590.net 的 AI 分析

如果 date.590.net 已经集成 AI 分析，MCP 服务器只需透传结果。

**检查 date.590.net 是否已有 AI 分析**:
```bash
curl -X POST https://date.590.net/api/generate \
  -H "Content-Type: application/json" \
  -d '{"stock_code":"002679"}'
```

看返回结果是否包含 AI 分析部分。

---

## 三、实施方案 A：直接集成

### 1. 修改 config.json

```json
{
  "ai": {
    "enabled": true,
    "provider": "deepseek",
    "api_key": "your-api-key",
    "base_url": "https://ark.cn-beijing.volces.com/api/v3/bots/",
    "model": "bot-20250220143551-jc9bt",
    "temperature": 1.0,
    "max_tokens": 4000
  }
}
```

### 2. 创建 AI 分析模块

创建 `ai_analyzer.py`:

```python
import json
import httpx
from typing import Optional

class DeepseekAnalyzer:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.system_prompt = """你是专业金融分析师..."""  # 完整提示词

    async def analyze(self, stock_data: dict) -> str:
        prompt = self._build_prompt(stock_data)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 1.0,
                    "max_tokens": 4000
                }
            )
            result = response.json()
            return result["choices"][0]["message"]["content"]

    def _build_prompt(self, data: dict) -> str:
        # 构建提示词
        return f"""股票代码: {data.get('stock_code')}
数据: {json.dumps(data, ensure_ascii=False, indent=2)}
请提供详细分析...
"""
```

### 3. 修改 server_sse.py

在 `analyze_stock` 工具中添加 AI 分析：

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "analyze_stock":
        # 1. 获取股票数据
        result = await stock_client.get_stock_analysis(stock_code)

        # 2. 如果启用 AI，进行分析
        if CONFIG["ai_enabled"] and ai_analyzer:
            ai_report = await ai_analyzer.analyze(result)
            result["ai_analysis"] = ai_report

        return result
```

---

## 四、快速实现

### 方式 1：使用现有 stock_analysis 的 Deepseek.py

将 `D:\ai\stock_analysis\Deepseek.py` 复制到 MCP 服务器目录，稍作修改即可使用。

### 方式 2：简化的 AI 分析

创建一个轻量级的 AI 分析版本，只保留核心功能。

---

## 五、需要用户提供的信息

1. **API Key**: 是否有可用的 Deepseek/火山引擎 API Key？
2. **提示词**: 是否需要完全复制 stock_analysis 的提示词，还是简化版？
3. **分析深度**: 需要多详细的分析？（简要点评 / 完整报告）

---

## 六、建议

**短期方案**: 先检查 date.590.net 返回的数据是否已包含 AI 分析，如果包含，MCP 服务器无需修改。

**长期方案**: 在 MCP 服务器中集成 AI 分析，减少对 date.590.net 的依赖，提高响应速度。
