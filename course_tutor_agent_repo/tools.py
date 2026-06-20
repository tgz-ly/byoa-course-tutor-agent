"""Tool definitions and implementations exposed to the LLM via function calling."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from database import get_connection, init_db

DATA_DIR = Path(__file__).parent / "course_data"


def _tokens(text: str) -> list[str]:
    lower = text.lower()
    # Course keywords improve recall for short Chinese questions without adding a tokenizer dependency.
    domain_terms = [
        "进程", "线程", "程序", "pcb", "死锁", "调度", "同步",
        "主键", "外键", "事务", "acid", "范式",
        "期望", "方差", "分布函数", "概率密度",
    ]
    matched_terms = [term for term in domain_terms if term in lower]
    chinese = re.findall(r"[\u4e00-\u9fff]{2,4}", lower)
    english = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]+", lower)
    return list(dict.fromkeys(matched_terms + chinese + english))


def search_course_material(course_type: str, query: str, top_k: int = 2) -> dict[str, Any]:
    """Search local course text and return top matching chunks."""
    path = DATA_DIR / f"{course_type}.txt"
    if not path.exists():
        return {"ok": False, "message": f"未找到课程资料：{path.name}", "results": []}

    text = path.read_text(encoding="utf-8")
    chunks = [c.strip() for c in re.split(r"\n\s*\n", text) if c.strip()]
    terms = _tokens(query)
    scored: list[tuple[int, str]] = []
    for chunk in chunks:
        lower = chunk.lower()
        score = sum(lower.count(term) for term in terms)
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    results = [
        {"rank": i + 1, "match_score": score, "content": chunk}
        for i, (score, chunk) in enumerate(scored[: max(1, min(top_k, 5))])
    ]
    return {"ok": bool(results), "query_terms": terms, "results": results}


def get_learning_profile(username: str, course_type: str) -> dict[str, Any]:
    """Read a user's long-term learning profile from SQLite."""
    init_db()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT username, course_type, weakness_summary, learning_strategy, updated_at
            FROM learning_profile
            WHERE username=? AND course_type=?
            """,
            (username, course_type),
        ).fetchone()
    if row is None:
        return {
            "ok": False,
            "message": "暂无学习画像，按普通教学策略回答。",
            "username": username,
            "course_type": course_type,
        }
    return {"ok": True, **dict(row)}


def record_learning_event(username: str, course_type: str, observation: str) -> dict[str, Any]:
    """Persist an observation generated during the current interaction."""
    init_db()
    observation = observation.strip()
    if not observation:
        return {"ok": False, "message": "observation 不能为空"}
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO learning_event(username, course_type, observation) VALUES (?, ?, ?)",
            (username, course_type, observation),
        )
    return {"ok": True, "event_id": cursor.lastrowid, "message": "学习观察已记录"}


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "search_course_material",
            "description": "检索本地专业课资料，返回与问题最相关的片段和匹配分数。",
            "parameters": {
                "type": "object",
                "properties": {
                    "course_type": {"type": "string", "enum": ["os", "database", "probability"]},
                    "query": {"type": "string"},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 5, "default": 2},
                },
                "required": ["course_type", "query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_learning_profile",
            "description": "从 SQLite 读取指定用户在指定课程下的长期学习画像。",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "course_type": {"type": "string", "enum": ["os", "database", "probability"]},
                },
                "required": ["username", "course_type"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_learning_event",
            "description": "把本轮暴露出的学习困难写入 SQLite，供后续画像更新。",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "course_type": {"type": "string", "enum": ["os", "database", "probability"]},
                    "observation": {"type": "string"},
                },
                "required": ["username", "course_type", "observation"],
                "additionalProperties": False,
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "search_course_material": search_course_material,
    "get_learning_profile": get_learning_profile,
    "record_learning_event": record_learning_event,
}


def execute_tool(name: str, arguments: str | dict[str, Any]) -> str:
    """Validate and execute a tool call; return JSON for the model context."""
    if name not in TOOL_FUNCTIONS:
        return json.dumps({"ok": False, "message": f"未知工具：{name}"}, ensure_ascii=False)
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        result = TOOL_FUNCTIONS[name](**args)
        return json.dumps(result, ensure_ascii=False)
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        return json.dumps({"ok": False, "message": f"工具参数错误：{exc}"}, ensure_ascii=False)
    except Exception as exc:  # defensive boundary around external tools
        return json.dumps({"ok": False, "message": f"工具执行失败：{exc}"}, ensure_ascii=False)
