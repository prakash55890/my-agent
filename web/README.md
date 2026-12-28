# My Agent (React + FastAPI)

    cd frontend
    npm install
    npm run build
    cd ../backend
    python -m pip install -r requirements.txt
    python -m uvicorn main:app

Open http://localhost:8000

Keys are read from ../.streamlit/secrets.toml. Without DATABASE_URL, data is saved
in backend/agent.db. Edit backend/about.txt to change what visitors can learn.
