"""Agent chat and direct execution endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models import ChatMessage, ChatSession, User
from app.orchestration.graph import WorkflowEngine
from app.schemas import AgentExecuteRequest, AgentResponse, ChatRequest
from app.security.sanitization import InputRejected, sanitize_user_input
from app.services.audit import record_audit

router = APIRouter(prefix="/agents", tags=["agents"])


def _sanitize(text: str) -> str:
    try:
        return sanitize_user_input(text)
    except InputRejected as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/chat", response_model=AgentResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("agents:use")),
) -> AgentResponse:
    message = _sanitize(payload.message)
    session: ChatSession | None = None
    if payload.session_id:
        session = db.get(ChatSession, payload.session_id)
        if session is None or session.user_id != user.id:
            raise HTTPException(status_code=404, detail="Chat session not found")
    if session is None:
        session = ChatSession(user_id=user.id, title=message[:80])
        db.add(session)
        db.commit()
        db.refresh(session)
    db.add(ChatMessage(session_id=session.id, role="user", content=message))
    db.commit()

    engine = WorkflowEngine(db, user)
    result = engine.run(request=message, student_id=payload.student_id, mode="chat")

    db.add(
        ChatMessage(
            session_id=session.id,
            role="assistant",
            content=result.get("final_answer") or "Awaiting human approval.",
            citations=result.get("citations", []),
            agent_outputs={
                "thread_id": result["thread_id"],
                "intent": result.get("intent"),
                "status": result.get("status"),
                "pending_action": result.get("pending_action"),
            },
        )
    )
    db.commit()
    record_audit(
        db, user, "agent.chat", "agent_thread", result["thread_id"],
        {"intent": result.get("intent"), "student_id": payload.student_id},
    )
    return AgentResponse(**result, session_id=session.id)


@router.post("/execute", response_model=AgentResponse)
def execute(
    payload: AgentExecuteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("agents:execute")),
) -> AgentResponse:
    request = _sanitize(payload.request or f"Run the {payload.agent} agent")
    engine = WorkflowEngine(db, user)
    result = engine.run(
        request=request,
        student_id=payload.student_id,
        mode="workflow" if payload.agent == "academic_advisor" else "chat",
        forced_agents=[payload.agent],
    )
    record_audit(
        db, user, "agent.execute", "agent_thread", result["thread_id"],
        {"agent": payload.agent, "student_id": payload.student_id},
    )
    return AgentResponse(**result)
