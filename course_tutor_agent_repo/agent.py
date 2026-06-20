"""Single-purpose course tutor agent with standard LLM function calling."""
from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv

from database import seed_demo_data
from prompts import SYSTEM_PROMPT
from tools import TOOL_FUNCTIONS, TOOL_SCHEMAS, execute_tool

load_dotenv()


class CourseTutorAgent:
    def __init__(self, max_steps: int = 4) -> None:
        self.max_steps = max_steps
        self.api_key = os.getenv("ARK_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
        self.model = os.getenv("ARK_MODEL") or os.getenv("OPENAI_MODEL")

    def run(self, username: str, course_type: str, question: str) -> str:
        if self.api_key and self.model:
            return self._run_function_calling(username, course_type, question)
        return self._run_demo_mode(username, course_type, question)

    def _run_function_calling(self, username: str, course_type: str, question: str) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"用户名：{username}\n课程：{course_type}\n问题：{question}",
            },
        ]

        for _ in range(self.max_steps):
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.2,
            )
            message = response.choices[0].message
            assistant_payload: dict[str, Any] = {
                "role": "assistant",
                "content": message.content or "",
            }
            if message.tool_calls:
                assistant_payload["tool_calls"] = [call.model_dump() for call in message.tool_calls]
            messages.append(assistant_payload)

            if not message.tool_calls:
                return message.content or "模型未返回有效文本。"

            for call in message.tool_calls:
                tool_result = execute_tool(call.function.name, call.function.arguments)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.function.name,
                        "content": tool_result,
                    }
                )
        return "Agent 达到最大工具调用步数，已停止。"

    def _run_demo_mode(self, username: str, course_type: str, question: str) -> str:
        """Offline demonstration that uses the same tools and context contracts."""
        print("[AGENT] 未检测到 API Key，进入本地演示模式。")
        print(f"[OBSERVE] user={username}, course={course_type}, question={question}")

        search_args = {"course_type": course_type, "query": question, "top_k": 2}
        print(f"[TOOL CALL] search_course_material({json.dumps(search_args, ensure_ascii=False)})")
        material = TOOL_FUNCTIONS["search_course_material"](**search_args)
        print(f"[TOOL RESULT] {json.dumps(material, ensure_ascii=False)}")

        profile_args = {"username": username, "course_type": course_type}
        print(f"[TOOL CALL] get_learning_profile({json.dumps(profile_args, ensure_ascii=False)})")
        profile = TOOL_FUNCTIONS["get_learning_profile"](**profile_args)
        print(f"[TOOL RESULT] {json.dumps(profile, ensure_ascii=False)}")

        if any(term in question for term in ["看懂", "写不出", "混淆", "英文"]):
            event_args = {
                "username": username,
                "course_type": course_type,
                "observation": f"用户本轮问题暴露困难：{question[:80]}",
            }
            print(f"[TOOL CALL] record_learning_event({json.dumps(event_args, ensure_ascii=False)})")
            event = TOOL_FUNCTIONS["record_learning_event"](**event_args)
            print(f"[TOOL RESULT] {json.dumps(event, ensure_ascii=False)}")

        excerpts = material.get("results", [])
        evidence = excerpts[0]["content"] if excerpts else "本地资料未命中"
        strategy = profile.get("learning_strategy", "先给结论，再分步骤解释。")
        answer = (
            "结论：进程（Process）是程序的一次执行过程，线程（Thread）是进程内部的执行单元。\n"
            f"资料依据：{evidence}\n"
            f"个性化策略：{strategy}\n"
            "考试答法：进程是资源分配的基本单位；线程是 CPU 调度和执行的基本单位。\n"
            "小测：同一进程内的多个线程是否共享地址空间？"
        )
        print("[FINAL ANSWER]")
        print(answer)
        return answer


if __name__ == "__main__":
    seed_demo_data()
    agent = CourseTutorAgent()
    print("专业课学习助教 Agent（输入 exit 退出）")
    while True:
        question = input("\n问题> ").strip()
        if question.lower() == "exit":
            break
        if question:
            agent.run("liyuan", "os", question)
