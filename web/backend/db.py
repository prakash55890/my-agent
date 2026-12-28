"""Tasks and notes. SQLite on your laptop, Postgres online (set DATABASE_URL)."""
import os
from pathlib import Path

from sqlalchemy import (Boolean, Column, Integer, MetaData, String, Table, Text,
                        create_engine, delete, insert, select, update)

url = os.getenv("DATABASE_URL") or f"sqlite:///{Path(__file__).parent / 'agent.db'}"
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = "postgresql+psycopg://" + url[len(prefix):]

engine = create_engine(url, pool_pre_ping=True)
meta = MetaData()
tasks = Table("tasks", meta,
              Column("id", Integer, primary_key=True),
              Column("title", String(300), nullable=False),
              Column("due", String(10), default=""),
              Column("done", Boolean, default=False))
notes = Table("notes", meta,
              Column("id", Integer, primary_key=True),
              Column("topic", String(100), nullable=False),
              Column("content", Text, nullable=False))
meta.create_all(engine)


def add_task(title: str, due_date: str = "") -> str:
    """Add a task to the planner.

    Args:
        title: What has to be done.
        due_date: Optional date as YYYY-MM-DD.
    """
    with engine.begin() as c:
        c.execute(insert(tasks).values(title=title[:300], due=due_date[:10]))
    return f"Added: {title}"


def list_tasks() -> list[dict]:
    """Show all tasks with their id and whether they are done."""
    with engine.connect() as c:
        rows = c.execute(select(tasks).order_by(tasks.c.done, tasks.c.id))
        return [dict(r._mapping) for r in rows]


def complete_task(task_id: int, done: bool = True) -> str:
    """Mark a task as finished.

    Args:
        task_id: The id of the task.
        done: False to open it again.
    """
    with engine.begin() as c:
        n = c.execute(update(tasks).where(tasks.c.id == task_id).values(done=done)).rowcount
    return "Updated." if n else "No task with that id."


def delete_task(task_id: int) -> None:
    with engine.begin() as c:
        c.execute(delete(tasks).where(tasks.c.id == task_id))


def save_note(topic: str, content: str) -> str:
    """Save study notes on a topic.

    Args:
        topic: Short topic name.
        content: The notes.
    """
    with engine.begin() as c:
        c.execute(insert(notes).values(topic=topic[:100], content=content[:20000]))
    return f"Saved note on {topic}"


def list_notes() -> list[dict]:
    """Read all saved study notes, newest first."""
    with engine.connect() as c:
        rows = c.execute(select(notes).order_by(notes.c.id.desc()).limit(50))
        return [dict(r._mapping) for r in rows]
