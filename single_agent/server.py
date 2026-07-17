from __future__ import annotations

import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv(os.path.join(os.path.dirname(__file__), "agent", ".env"))

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types as genai_types  # noqa: E402

from agent.agent import root_agent  # noqa: E402
from judge import judge_turn  # noqa: E402

APP_NAME = "adk_judge_app"
USER_ID = "web_user"

app = FastAPI(title="ADK Agent + LLM Judge")
runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)

# one session per process for this minimal demo; swap for per-browser-session
# ids + DatabaseSessionService if you need real multi-user state
_session_id: str | None = None


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    judge: dict


@app.on_event("startup")
async def _create_session() -> None:
    global _session_id
    _session_id = str(uuid.uuid4())
    await runner.session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=_session_id
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    user_message = genai_types.Content(
        role="user", parts=[genai_types.Part(text=req.message)]
    )

    final_text = ""
    async for event in runner.run_async(
        user_id=USER_ID, session_id=_session_id, new_message=user_message
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    final_text = part.text

    scores = await judge_turn(req.message, final_text)

    return ChatResponse(response=final_text, judge=scores)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(os.path.join(static_dir, "index.html"))
