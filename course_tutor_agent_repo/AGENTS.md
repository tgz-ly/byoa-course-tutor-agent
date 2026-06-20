# Agent development guide

- Run deterministic demo: `python demo.py`
- Core orchestration: `agent.py`
- Tool contracts: `tools.py`
- Do not commit `.env` or `data/agent.db`.
- Keep tool outputs JSON serializable and do not change existing function names without updating schemas.
- After modifying tools, run `python demo.py` and verify that every tool call returns valid JSON.
