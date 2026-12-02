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
==============================================================================
"""

import logging
import os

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
        reply_text = ask_model(model_history, user_message)
        try:
            record_activity(request.user, StudySession.ActivityType.AI_CHAT, MINUTES_PER_REPLY)
        except Exception:
            # The student still gets their answer if the stats can't be saved
            logger.exception("Could not record chat activity")
        return Response({"reply": reply_text})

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
