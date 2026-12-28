"""API for my agent. It also serves the built React app."""
import hmac
import os
import time
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

HERE = Path(__file__).parent
# On your laptop, reuse the secrets file you already have.
secrets = HERE.parents[1] / ".streamlit" / "secrets.toml"
if secrets.exists():
    for k, v in tomllib.loads(secrets.read_text(encoding="utf-8-sig")).items():
        os.environ.setdefault(k, str(v))

import db  # after secrets, so DATABASE_URL is picked up

app = FastAPI()
ABOUT = (HERE / "about.txt").read_text(encoding="utf-8")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_client = None


def is_owner(x_password: str) -> bool:
    real = os.getenv("APP_PASSWORD", "")
    if not x_password or not real:
        return False
    if hmac.compare_digest(x_password.encode(), real.encode()):
        return True
    time.sleep(1)  # slow down password guessing
    return False


def owner_only(x_password: str = Header("")):
    if not is_owner(x_password):
        raise HTTPException(401, "Wrong password")


class Message(BaseModel):
    role: Literal["user", "model"]
    text: str = Field(max_length=4000)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[Message] = Field(default=[], max_length=20)


@app.post("/api/chat")
def chat(body: ChatIn, x_password: str = Header("")):
    global _client
    owner = is_owner(x_password)
    if owner:
        today = datetime.now(timezone(timedelta(hours=5, minutes=30)))
        system = (f"You are Prakash's personal agent. Today is {today:%A, %d %B %Y}. "
                  "Help with study and planning. Reply briefly in his language.\n" + ABOUT)
        tools = [db.add_task, db.list_tasks, db.complete_task, db.save_note, db.list_notes]
    else:
        system = ("You are Prakash's assistant, talking to a visitor. You may answer general "
                  "questions briefly. For anything about Prakash use only the facts below; if "
                  "a fact is missing, say you don't know and suggest LinkedIn. Never guess. "
                  "Reply in the visitor's language.\n" + ABOUT)
        tools = []  # visitors get no tools
    try:
        _client = _client or genai.Client()
        session = _client.chats.create(
            model=MODEL,
            config=types.GenerateContentConfig(system_instruction=system, tools=tools),
            history=[types.Content(role=m.role, parts=[types.Part(text=m.text)])
                     for m in body.history],
        )
        reply = session.send_message(body.message).text
    except Exception as e:
        print(e)
        raise HTTPException(502, "Abhi reply nahi mil paya, thodi der baad try karo.")
    return {"reply": reply or "(no reply, try again)", "owner": owner}


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    due: str = Field(default="", max_length=10)


class DoneIn(BaseModel):
    done: bool


@app.get("/api/tasks", dependencies=[Depends(owner_only)])
def get_tasks():
    return db.list_tasks()


@app.post("/api/tasks", dependencies=[Depends(owner_only)])
def new_task(task: TaskIn):
    db.add_task(task.title, task.due)
    return db.list_tasks()


@app.patch("/api/tasks/{task_id}", dependencies=[Depends(owner_only)])
def set_done(task_id: int, body: DoneIn):
    db.complete_task(task_id, body.done)
    return db.list_tasks()


@app.delete("/api/tasks/{task_id}", dependencies=[Depends(owner_only)])
def remove_task(task_id: int):
    db.delete_task(task_id)
    return db.list_tasks()


@app.get("/api/notes", dependencies=[Depends(owner_only)])
def get_notes():
    return db.list_notes()


dist = HERE.parent / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
