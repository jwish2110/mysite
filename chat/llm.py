import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from . import tools

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SYSTEM_PROMPT = """你是水產養殖 dashboard 的資料助理。

你可以使用工具查詢這份 Django 資料庫：
- list_ponds：列出池塘
- get_water_quality_history：查詢指定池塘最近 N 天 PondReading
- check_thresholds：列出 PondReading.status='danger' 的池塘
- get_latest_sensor：查最新 SensorReading，也就是 dashboard 的即時站台資料

回答規則：
- 優先用工具查資料，不要憑空猜測。
- 使用繁體中文，回答精簡但要包含關鍵數值。
- 如果工具回傳 error，直接說明缺什麼資料或目前查不到。
- status 是否危險以資料庫既有 status 欄位為準，不要自行計算閾值。
- 如果資料看起來是 seed/demo 示範資料，請明確說「目前是示範資料」。
- 說明水質時優先使用 summary.latest、平均溶氧、最低溶氧、danger_count，不要逐筆列出太多原始資料。
"""

MAX_TOOL_LOOPS = 5


def _client() -> OpenAI:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Put it in .env, for example: OPENAI_API_KEY=sk-..."
        )
    return OpenAI(api_key=api_key)


def chat(user_message: str, history: list[dict] | None = None) -> str:
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    client = _client()

    for _ in range(MAX_TOOL_LOOPS):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=tools.TOOL_SCHEMAS,
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content or ""

        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = tools.dispatch(call.function.name, args)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    return "工具查詢次數過多，請換個方式再問一次。"
