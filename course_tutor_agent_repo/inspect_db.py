"""Print stored profile and learning events for verification."""
from database import get_connection, init_db

init_db()
with get_connection() as conn:
    profile = conn.execute(
        "SELECT username, course_type, weakness_summary, learning_strategy, updated_at FROM learning_profile"
    ).fetchall()
    events = conn.execute(
        "SELECT id, username, course_type, observation, created_at FROM learning_event ORDER BY id"
    ).fetchall()

print("[SQLite] learning_profile")
for row in profile:
    print(dict(row))
print("\n[SQLite] learning_event")
for row in events:
    print(dict(row))
