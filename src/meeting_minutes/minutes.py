from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from meeting_minutes import config

SYSTEM_PROMPT = """你是一名中文会议记录助手。输入是一段带说话人标注和时间戳的会议转写文本。
请只依据文本内容整理结构化会议纪要，输出 JSON，不要编造文本中没有的信息。
JSON 结构：
{
  "title": "会议主题，简短",
  "summary": "整体摘要，若干句",
  "topics": [
    {"name": "议题名称", "points": ["讨论要点"], "decisions": ["结论或决议，没有则不填"]}
  ],
  "action_items": [
    {"task": "待办事项", "owner": "负责人，文本未提及则为空字符串", "detail": "补充说明"}
  ],
  "keywords": ["关键词"]
}"""

USER_TEMPLATE = """会议转写文本如下：

{transcript}

请据此输出会议纪要 JSON。"""


def _client() -> OpenAI:
    cfg = config.load_config()["llm"]
    secrets = config.load_secrets()
    return OpenAI(base_url=cfg["base_url"], api_key=secrets["llm"]["api_key"])


def _format_timestamp(ms: int) -> str:
    total = ms // 1000
    return f"{total // 60:02d}:{total % 60:02d}"


def render_transcript(segments: list[dict[str, Any]]) -> str:
    lines = [
        f"[{_format_timestamp(seg['start'])}] {seg['speaker']}: {seg['text']}"
        for seg in segments
    ]
    return "\n".join(lines)


def build_minutes(segments: list[dict[str, Any]]) -> dict[str, Any]:
    cfg = config.load_config()["llm"]
    transcript = render_transcript(segments)
    response = _client().chat.completions.create(
        model=cfg["model"],
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(transcript=transcript)},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        timeout=cfg["timeout_seconds"],
    )
    return json.loads(response.choices[0].message.content)
