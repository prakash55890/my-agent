"""My personal agent: coding helper, study helper and daily planner."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from google import genai
from google.genai import types

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
HOME = Path(__file__).resolve().parent
DATA = HOME / "data"                      # tasks and notes are saved here
# The folder the agent can work in: python agent.py path/to/project
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else HOME / "workspace").resolve()


def _safe(path: str) -> Path:
    """Keep the agent inside ROOT and away from hidden files like .env."""
    p = (ROOT / path).resolve()
    if not p.is_relative_to(ROOT):
        raise ValueError("That path is outside the project folder.")
    if any(part.startswith(".") for part in p.relative_to(ROOT).parts):
        raise ValueError("Hidden files are blocked.")
    return p


def _confirm(question: str) -> bool:
    return input(f"\n  {question} (y/n): ").strip().lower() == "y"


# ---------- Coding tools ----------
def list_files(folder: str = ".") -> str:
    """List files and folders inside the project folder.

    Args:
        folder: Folder path relative to the project folder.
    """
    items = sorted(_safe(folder).iterdir())
    names = [i.name + ("/" if i.is_dir() else "") for i in items if not i.name.startswith(".")]
    return "\n".join(names[:200]) or "(empty)"


def read_file(path: str) -> str:
    """Read a text file from the project folder.

    Args:
        path: File path relative to the project folder.
    """
    return _safe(path).read_text(encoding="utf-8")[:30000]


def write_file(path: str, content: str) -> str:
    """Create or replace a file. The user is asked to approve first.

    Args:
        path: File path relative to the project folder.
        content: The full new content of the file.
    """
    target = _safe(path)
    print(f"\n----- new content of {path} -----\n{content}\n-----")
    if not _confirm(f"Save {path}?"):
        return "The user said no. The file was not changed."
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.with_name(target.name + ".bak").write_bytes(target.read_bytes())
    target.write_text(content, encoding="utf-8")
    return f"Saved {path}"


def run_python(path: str) -> str:
    """Run a Python file and return its output. The user is asked to approve first.

    Args:
        path: Python file path relative to the project folder.
    """
    target = _safe(path)
    if not _confirm(f"Run {path}? Only say yes if you trust the code."):
        return "The user said no. The file was not run."
    try:
        r = subprocess.run([sys.executable, str(target)], cwd=ROOT,
                           capture_output=True, text=True, timeout=30,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "Stopped: it ran for more than 30 seconds."
    return f"exit code {r.returncode}\n{r.stdout[-5000:]}\n{r.stderr[-5000:]}"


# ---------- Planner tools ----------
def _load() -> list:
    f = DATA / "tasks.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def _save(tasks: list) -> None:
    DATA.mkdir(exist_ok=True)
    (DATA / "tasks.json").write_text(json.dumps(tasks, indent=2), encoding="utf-8")


def add_task(title: str, due_date: str = "") -> str:
    """Add a task to the planner.

    Args:
        title: What has to be done.
        due_date: Optional date as YYYY-MM-DD.
    """
    tasks = _load()
    new_id = max((t["id"] for t in tasks), default=0) + 1
    tasks.append({"id": new_id, "title": title, "due": due_date, "done": False})
    _save(tasks)
    return f"Added task {new_id}: {title}"


def list_tasks() -> str:
    """Show all tasks that are not finished."""
    open_tasks = [t for t in _load() if not t["done"]]
    return json.dumps(open_tasks) if open_tasks else "No open tasks."


def complete_task(task_id: int) -> str:
    """Mark a task as finished.

    Args:
        task_id: The number of the task.
    """
    tasks = _load()
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = True
            _save(tasks)
            return f"Done: {t['title']}"
    return "No task with that number."


# ---------- Study tools ----------
def save_note(topic: str, content: str) -> str:
    """Save study notes on a topic. New notes are added below old ones.

    Args:
        topic: Short topic name, for example "react hooks".
        content: Notes in Markdown.
    """
    name = "".join(c if c.isalnum() else "-" for c in topic.lower()).strip("-") or "note"
    folder = DATA / "notes"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{name}.md").open("a", encoding="utf-8") as f:
        f.write(content + "\n\n")
    return f"Saved in data/notes/{name}.md"


def read_notes(topic: str = "") -> str:
    """Read saved notes. With no topic, list the saved topics.

    Args:
        topic: Topic name, or empty to list topics.
    """
    folder = DATA / "notes"
    topics = sorted(p.stem for p in folder.glob("*.md")) if folder.exists() else []
    name = "".join(c if c.isalnum() else "-" for c in topic.lower()).strip("-")
    if name in topics:
        return (folder / f"{name}.md").read_text(encoding="utf-8")[:30000]
    return "Saved topics: " + (", ".join(topics) or "none yet")


TOOLS = [list_files, read_file, write_file, run_python,
         add_task, list_tasks, complete_task, save_note, read_notes]


def instructions() -> str:
    return f"""You are a personal agent for Prakash, a B.Tech IT student. Today is {datetime.now():%A, %d %B %Y}.
Reply briefly, in the language the user writes in (English or Hinglish).
Coding: read the files before you suggest changes. Explain the bug in simple words.
Study: explain with a small example, then ask one question to check understanding.
Planning: use the task tools. Never invent tasks."""


def main() -> None:
    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("Set GEMINI_API_KEY first. See README.md")
    ROOT.mkdir(parents=True, exist_ok=True)
    client = genai.Client()
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(system_instruction=instructions(), tools=TOOLS),
    )
    print(f"Agent ready. Project folder: {ROOT}\nType 'exit' to quit.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"exit", "quit"}:
            break
        if not text:
            continue
        try:
            print("\nAgent:", chat.send_message(text).text or "(no reply, try again)")
        except Exception as e:  # keep chatting after network or rate-limit errors
            print("\nError:", e)


if __name__ == "__main__":
    main()
