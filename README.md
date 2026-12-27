# My Agent

A terminal agent in Python that helps with coding, study and daily planning.

## Setup (Windows PowerShell, Python 3.10+)

1. Get a free API key from https://aistudio.google.com/apikey
2. Open PowerShell in this folder and run:

        pip install -r requirements.txt
        $env:GEMINI_API_KEY="paste-your-key-here"
        python agent.py

To work on one of your projects:

        python agent.py "C:\path\to\your\project"

## Try these

- Add task: revise DBMS tomorrow
- What are my pending tasks?
- Explain React useState and save notes
- List my files and find the bug in app.py

## Safety

- It asks before saving or running any file. Read it before you type y.
- A Python file you allow it to run can access your whole computer.
- Free tier data can be used by Google to improve its products. Do not share passwords or private data.
- Never put your API key in the code or on GitHub.

## If something fails

- Error 429: you hit the free limit. Wait and try again.
- Model not found: set a different one, for example `$env:GEMINI_MODEL="gemini-3.6-flash"`
