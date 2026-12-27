"""Streaming Genie AI chat endpoints (SSE with live tool-call traces and cart sync)."""

import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChatMessage, User
from app.routers.auth import get_current_user
from app.schemas import ChatMessageOut, ChatRequest
from app.services.agent import run_genie_turn


router = APIRouter(prefix="/api/chat", tags=["Genie Agent Chat"])


@router.get("/history", response_model=list[ChatMessageOut])
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [ChatMessageOut.model_validate(r) for r in rows]


@router.delete("/history", status_code=204)
def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).delete()
    db.commit()


@router.post("")
async def chat_stream(
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Stream Genie's response over SSE with visible MCP tool calls and live cart updates."""

    async def event_stream():
        async for evt in run_genie_turn(db=db, user=current_user, user_message=body.message):
            event_name = evt["event"]
            payload = json.dumps(evt["data"], ensure_ascii=False)
            yield f"event: {event_name}\ndata: {payload}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

