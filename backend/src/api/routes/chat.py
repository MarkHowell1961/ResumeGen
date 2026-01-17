import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from ...models import (
    ChatMessage,
    ChatSession,
    LLMProvider,
    IterationRequest,
    IterationResponse,
    ResumeVariant,
    VariantFocus,
)
from ...storage.database import get_db
from ...storage.repositories.chat_repo import ChatRepository
from ...storage.repositories.resume_repo import ResumeRepository
from ...storage.repositories.job_repo import JobRepository
from ...core.llm import get_provider, LLMError
from ...core.generator import engine, ResumeGenerationError

router = APIRouter()


async def get_chat_repo() -> ChatRepository:
    """Get a chat repository instance."""
    db = await get_db()
    return ChatRepository(db)


async def get_resume_repo() -> ResumeRepository:
    """Get a resume repository instance."""
    db = await get_db()
    return ResumeRepository(db)


async def get_job_repo() -> JobRepository:
    """Get a job repository instance."""
    db = await get_db()
    return JobRepository(db)


@router.get("/sessions", response_model=list[ChatSession])
async def list_sessions(job_id: str | None = None, limit: int = Query(default=50, le=100)):
    """List chat sessions, optionally filtered by job."""
    repo = await get_chat_repo()

    if job_id:
        return await repo.list_by_job(job_id, limit)
    else:
        cursor = await repo.db.execute(
            "SELECT * FROM chat_sessions ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        )
        rows = await cursor.fetchall()
        return [repo._row_to_session(row) for row in rows]


@router.get("/sessions/{session_id}", response_model=ChatSession)
async def get_session(session_id: str):
    """Get a chat session by ID."""
    repo = await get_chat_repo()
    session = await repo.get_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return session


@router.post("/sessions", response_model=ChatSession)
async def create_session(
    variant_id: str,
    job_id: str,
    llm_provider: str,
    model: str,
):
    """Create a new chat session for a variant."""
    repo = await get_chat_repo()
    resume_repo = await get_resume_repo()
    job_repo = await get_job_repo()

    resume = await resume_repo.get_by_id(variant_id)
    if not resume:
        raise HTTPException(status_code=404, detail=f"Variant '{variant_id}' not found")

    job = await job_repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    session_id = str(uuid.uuid4())

    try:
        return await repo.create(session_id, variant_id, job_id, llm_provider, model)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/messages", response_model=ChatMessage)
async def add_message(
    session_id: str,
    role: Annotated[str, Query(..., pattern="^(user|assistant|system)$")],
    content: str,
):
    """Add a message to a chat session."""
    repo = await get_chat_repo()

    session = await repo.get_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")

    return await repo.add_message(session_id, role, content)


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session."""
    repo = await get_chat_repo()

    deleted = await repo.delete(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")

    return {"message": "Session deleted successfully"}


@router.post("/refine", response_model=IterationResponse)
async def refine_variant(request: IterationRequest):
    """Refine a resume variant based on chat instruction.

    This endpoint:
    1. Gets the current resume variant
    2. Applies the user's instruction via LLM
    3. Updates the resume
    4. Adds the message to the chat session
    """
    try:
        chat_repo = await get_chat_repo()
        resume_repo = await get_resume_repo()

        current_resume = await resume_repo.get_by_id(request.variant_id)
        if not current_resume:
            raise HTTPException(
                status_code=404,
                detail=f"Variant '{request.variant_id}' not found",
            )

        response = await engine.iterate_variant(
            current_resume=current_resume,
            instruction=request.instruction,
            llm_provider=request.llm_provider,
            model=request.model,
        )

        from ...models.resume import ResumeUpdate

        await resume_repo.update(
            request.variant_id, ResumeUpdate.model_validate(response.updated_variant.resume)
        )

        existing_session = await chat_repo.get_by_variant_id(request.variant_id)
        if existing_session:
            await chat_repo.add_message(existing_session.id, "user", request.instruction)
            await chat_repo.add_message(
                existing_session.id,
                "assistant",
                f"Applied changes: {', '.join(response.changes_made)}",
            )

        return response

    except HTTPException:
        raise
    except ResumeGenerationError as e:
        raise HTTPException(status_code=500, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
