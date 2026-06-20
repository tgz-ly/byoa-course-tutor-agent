# 基于学习画像的专业课助教 Agent（BYOA 实验二）

这是从原 Python 专业课智能助教作业中抽取出的单用途 Agent。它通过标准 LLM function calling 调用本地课程资料检索、SQLite 学习画像查询和学习事件记录工具。

## 架构

- Agent brain: `agent.py`
- Core system prompt: `prompts.py`
- Tool schemas / tool implementations: `tools.py`
- SQLite context: `database.py`
- Local RAG context: `course_data/*.txt`

## Tools / Skills

1. `search_course_material`: 解析本地课程文本并返回 Top-K 片段。
2. `get_learning_profile`: 查询 SQLite 中的长期学习画像。
3. `record_learning_event`: 写入本轮学习观察，供后续画像更新。

## 运行

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python demo.py
```

未配置 API Key 时会进入本地演示模式；配置 OpenAI-compatible API 后会执行标准 function calling 循环。

## 环境变量

- `ARK_API_KEY`
- `ARK_BASE_URL`
- `ARK_MODEL`

## 安全说明

不要把 `.env` 或真实 API Key 提交到仓库。
