"""Deterministic execution demo used for the report screenshots."""
from database import seed_demo_data
from agent import CourseTutorAgent

seed_demo_data()
agent = CourseTutorAgent()

cases = [
    "process 是什么？请结合本地资料解释。",
    "我能看懂进程和线程，但考试时写不出区别。",
]

for index, question in enumerate(cases, start=1):
    print("\n" + "=" * 24 + f" DEMO {index} " + "=" * 24)
    agent.run("liyuan", "os", question)
