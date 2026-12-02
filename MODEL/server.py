"""
==============================================================================
ANSE Model Service — FastAPI wrapper around the Qwen agent
==============================================================================
Runs as its own process so the model is loaded ONCE and stays on the GPU,
independent of Django restarts/workers.

Run (from MODEL/, with its venv active):
    uvicorn server:app --port 8001

Endpoints:
    GET  /health  → {"status": "ok", "model": "..."}
    POST /chat    → body {"messages": [{"role": "user"|"assistant", "content": "..."}]}
                    returns {"reply": "..."}
==============================================================================
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

# Load MODEL/.env before importing the agent (it reads config at import time)
load_dotenv(Path(__file__).resolve().parent / ".env")

from fastapi import FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from AGENT.agent import QwenAgent  # noqa: E402

logging.basicConfig(level=logging.INFO)

agent = None


@asynccontextmanager
async def lifespan(app):
    global agent
    agent = QwenAgent()
    yield


app = FastAPI(title="ANSE Model Service", lifespan=lifespan)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)


@app.get("/health")
def health():
    return {"status": "ok", "model": agent.model_id if agent else None}


@app.post("/chat")
def chat(req: ChatRequest):
    # Sync def → FastAPI runs it in a threadpool, so generation doesn't block the event loop
    if req.messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="Last message must be from the user.")
    reply = agent.generate([m.model_dump() for m in req.messages])
    return {"reply": reply}
