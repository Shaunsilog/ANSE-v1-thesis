"""
==============================================================================
ANSE Chat — Views
==============================================================================
Handles chat requests from the React frontend and forwards them to the
ANSE Model Service (MODEL/server.py), which runs a pretrained Qwen model
loaded directly via Hugging Face Transformers.

The frontend sends the user's message (and conversation history) via POST,
and this view returns the AI's response.

History: Google Gemini → local Ollama/Qwen (Shaun) → self-hosted Qwen
via Transformers. The system prompt now lives ONLY in MODEL/AGENT/agent.py,
so there is no second copy here to keep in sync.

ANSE v1 deployment (Dec 2026): when LLM_BASE_URL is set, chat goes to Gemma 4
on Cloudflare Workers AI (OpenAI-compatible API) instead of the laptop's Qwen
service, with the same prompt (read from MODEL/AGENT/agent.py without loading
the model). Without LLM_BASE_URL it uses the local Qwen service as before.
A small daily reply cap keeps v1 from using up the Cloudflare account's free
neurons, which the main ANSE app shares.
==============================================================================
"""

import ast
import logging
import os
from datetime import date
from pathlib import Path

from django.core.cache import cache

import requests as http_requests
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework import status

from progress.activity import record_activity
from progress.models import StudySession

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Model Service Configuration
# --------------------------------------------------------------------------
MODEL_SERVICE_URL = os.getenv("MODEL_SERVICE_URL", "http://localhost:8001")
MODEL_SERVICE_TIMEOUT = int(os.getenv("MODEL_SERVICE_TIMEOUT", "180"))

# Cloud model (v1 deployment): Gemma 4 on Cloudflare Workers AI
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "@cf/google/gemma-4-26b-a4b-it")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "700"))
DAILY_REPLY_CAP = int(os.getenv("DAILY_REPLY_CAP", "100"))  # whole site, per day


def _system_prompt():
    """ANSE_SYSTEM_INSTRUCTION from MODEL/AGENT/agent.py, read as text (no torch needed)."""
    path = Path(__file__).resolve().parents[2] / "MODEL" / "AGENT" / "agent.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ANSE_SYSTEM_INSTRUCTION" for t in node.targets):
            return node.value.value
    raise RuntimeError("ANSE_SYSTEM_INSTRUCTION not found")


class DailyCapReached(Exception):
    """v1 answered DAILY_REPLY_CAP messages today."""


def _count_reply():
    key = f"v1-replies:{date.today().isoformat()}"
    cache.add(key, 0, 60 * 60 * 26)
    if cache.incr(key) > DAILY_REPLY_CAP:
        raise DailyCapReached()


def ask_cloud(history, user_message):
    """Gemma 4 on Cloudflare: POST {LLM_BASE_URL}/chat/completions."""
    _count_reply()
    messages = [{"role": "system", "content": _system_prompt()}]
    messages += history[-MAX_HISTORY_TURNS:]
    messages.append({"role": "user", "content": user_message})
    headers = {"Authorization": f"Bearer {LLM_API_KEY}"} if LLM_API_KEY else {}
    r = http_requests.post(
        f"{LLM_BASE_URL}/chat/completions",
        json={"model": LLM_MODEL, "messages": messages, "max_tokens": LLM_MAX_TOKENS,
              "chat_template_kwargs": {"enable_thinking": False}},
        headers=headers,
        timeout=MODEL_SERVICE_TIMEOUT,
    )
    r.raise_for_status()
    return (r.json()["choices"][0]["message"].get("content") or "").strip()


# Only the most recent turns are sent, so long chats don't overflow the
# model's context window or slow every reply down.
MAX_HISTORY_TURNS = 20
MAX_MESSAGE_CHARS = 8000

# An estimate: each answered message counts as one minute of study
MINUTES_PER_REPLY = 1


def ask_model(history, user_message):
    """
    Sends the conversation to the ANSE Model Service and returns the
    assistant's reply text.
    """
    messages = history[-MAX_HISTORY_TURNS:]
    messages.append({"role": "user", "content": user_message})

    r = http_requests.post(
        f"{MODEL_SERVICE_URL}/chat",
        json={"messages": messages},
        timeout=MODEL_SERVICE_TIMEOUT,
    )
    r.raise_for_status()
    return r.json()["reply"]


class ChatUserThrottle(UserRateThrottle):
    """Per student, because every message uses the one GPU."""

    scope = "chat"


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([ChatUserThrottle])
def chat(request):
    """
    POST /api/chat/

    Accepts JSON body:
    {
        "message": "User's question here",
        "history": [
            {"role": "user", "text": "previous user message"},
            {"role": "model", "text": "previous AI response"}
        ]
    }

    Returns JSON:
    {
        "reply": "AI's response text"
    }
    """
    user_message = str(request.data.get("message", "")).strip()
    if not user_message:
        return Response(
            {"error": "Message is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(user_message) > MAX_MESSAGE_CHARS:
        return Response(
            {"error": f"Message is too long (max {MAX_MESSAGE_CHARS} characters)."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Convert frontend history format → model service format
    # Frontend sends: {role: "user"/"model", text: "..."}
    # Service expects: {role: "user"/"assistant", content: "..."}
    raw_history = request.data.get("history", [])
    if not isinstance(raw_history, list):
        raw_history = []
    model_history = []
    for entry in raw_history:
        if not isinstance(entry, dict):
            continue
        text = str(entry.get("text", ""))[:MAX_MESSAGE_CHARS]
        if not text:
            continue
        model_history.append({
            "role": "assistant" if entry.get("role") == "model" else "user",
            "content": text,
        })

    try:
        reply_text = ask_cloud(model_history, user_message) if LLM_BASE_URL else ask_model(model_history, user_message)
        try:
            record_activity(request.user, StudySession.ActivityType.AI_CHAT, MINUTES_PER_REPLY)
        except Exception:
            # The student still gets their answer if the stats can't be saved
            logger.exception("Could not record chat activity")
        return Response({"reply": reply_text})

    except DailyCapReached:
        return Response(
            {"error": "ANSE has answered enough for today. Please come back tomorrow."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    except http_requests.ConnectionError:
        logger.error("Cannot connect to model service at %s", MODEL_SERVICE_URL)
        return Response(
            {"error": "Cannot connect to the AI service. Is the model service running?"},
            status=status.HTTP_502_BAD_GATEWAY,
        )
    except http_requests.Timeout:
        logger.error("Model service request timed out")
        return Response(
            {"error": "AI service timed out. Please try again."},
            status=status.HTTP_504_GATEWAY_TIMEOUT,
        )
    except Exception:
        # Log details server-side only — don't leak internals to the browser
        logger.exception("Model service error")
        return Response(
            {"error": "AI service error. Please try again."},
            status=status.HTTP_502_BAD_GATEWAY,
        )
