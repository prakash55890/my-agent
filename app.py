"""Web version of my agent. Visitors can ask about me; my password unlocks tools."""
import streamlit as st
from google import genai
from google.genai import types

# File and run tools are left out on purpose: never expose them on a website.
from agent import (MODEL, add_task, complete_task, instructions,
list_tasks, read_notes, save_note)

# Everything written here can be told to ANY visitor. No phone number or address.
ABOUT_ME = """
Name: Prakash kumar jha
Intro: I am a B.Tech IT student who is interested in frontend and full-stack
web development. I am currently learning React.
Studying: B.Tech Information Technology, 3rd year (batch 2024-2028)
College: B.P. Poddar Institute of Management and Technology, Kolkata (MAKAUT)
Skills: Java, OOPs, DSA, HTML, CSS, JavaScript, React (learning)
Core subjects: Data Structures and Algorithms (DSA) and OOPs, both in Java
Tools: VS Code, Git, GitHub
Projects:
- My Agent: a personal AI assistant using Python, Gemini API and Streamlit.
  Code: https://github.com/prakash55890/my-agent
Internship: looking for a frontend / full-stack developer internship
GitHub: https://github.com/prakash55890
LinkedIn: https://www.linkedin.com/in/prakashkumarjha07
Experience: Full-Stack Developer intern at Cognifyz Technologies (completed)  """

GUEST_RULES = f"""You are Prakash's assistant, talking to a visitor.
You may answer general questions (maths, coding, study) briefly.
For anything about Prakash, use only the facts below. If a fact about him is not
there, say you don't know and suggest contacting him on LinkedIn. Never guess.
Never say where he is right now.
Reply in the visitor's language (English or Hinglish).
{ABOUT_ME}"""

st.set_page_config(page_title="Prakash ka Agent", page_icon="🤖")
st.title("🤖 Prakash ka Agent")

try:
    ready = "GEMINI_API_KEY" in st.secrets
except FileNotFoundError:  # no secrets file at all
    ready = False
if not ready:
    st.error("Add GEMINI_API_KEY in the app secrets.")
    st.stop()

password = st.secrets.get("APP_PASSWORD")
typed = st.sidebar.text_input("Owner password", type="password")
owner = bool(password) and typed == password
st.caption("Owner mode" if owner else "Prakash ke baare mein kuch bhi poochho.")

# Separate chats, so a visitor never sees the owner's messages.
key = "owner" if owner else "guest"
if "client" not in st.session_state:
    st.session_state.client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
if key not in st.session_state:
    if owner:
        system = (instructions() + "\nThe student is Prakash." + ABOUT_ME
                  + "\nThis is the web app. You cannot read, write or run files here.")
        tools = [add_task, list_tasks, complete_task, save_note, read_notes]
    else:
        system, tools = GUEST_RULES, []  # visitors get no tools
    chat = st.session_state.client.chats.create(
        model=st.secrets.get("GEMINI_MODEL", MODEL),
        config=types.GenerateContentConfig(system_instruction=system, tools=tools),
    )
    st.session_state[key] = {"chat": chat, "messages": []}
current = st.session_state[key]

for role, text in current["messages"]:
    st.chat_message(role).write(text)

if prompt := st.chat_input("Ask something..."):
    st.chat_message("user").write(prompt)
    with st.spinner("Thinking..."):
        try:
            reply = current["chat"].send_message(prompt).text or "(no reply, try again)"
        except Exception as e:
            print(e)  # details only in the server log
            reply = "Abhi reply nahi mil paya, thodi der baad try karo."
    st.chat_message("assistant").write(reply)
    current["messages"] += [("user", prompt), ("assistant", reply)]
