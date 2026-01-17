import json
from datetime import datetime
from typing import Optional

import aiosqlite

from ...models.llm import ChatMessage, ChatSession, LLMProvider


class ChatRepository:
    """Repository for chat session CRUD operations."""

    def __init__(self, db: aiosqlite.Connection):
        self.db = db

    async def create(
        self,
        session_id: str,
        variant_id: str,
        job_id: str,
        llm_provider: str,
        model: str,
    ) -> ChatSession:
        """Create a new chat session."""
        now = datetime.utcnow().isoformat()

        await self.db.execute(
            """
            INSERT INTO chat_sessions (
                id, variant_id, job_id, llm_provider, model, messages_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                variant_id,
                job_id,
                llm_provider,
                model,
                json.dumps([]),
                now,
                now,
            ),
        )
        await self.db.commit()

        return ChatSession(
            id=session_id,
            variant_id=variant_id,
            job_id=job_id,
            messages=[],
            llm_provider=LLMProvider(llm_provider),
            model=model,
        )

    async def get_by_id(self, session_id: str) -> Optional[ChatSession]:
        """Get a chat session by ID."""
        cursor = await self.db.execute(
            "SELECT * FROM chat_sessions WHERE id = ?",
            (session_id,),
        )
        row = await cursor.fetchone()

        if not row:
            return None

        return self._row_to_session(row)

    async def get_by_variant_id(self, variant_id: str) -> Optional[ChatSession]:
        """Get the active chat session for a variant."""
        cursor = await self.db.execute(
            "SELECT * FROM chat_sessions WHERE variant_id = ? ORDER BY created_at DESC LIMIT 1",
            (variant_id,),
        )
        row = await cursor.fetchone()

        if not row:
            return None

        return self._row_to_session(row)

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
    ) -> Optional[ChatMessage]:
        """Add a message to a chat session."""
        session = await self.get_by_id(session_id)
        if not session:
            return None

        message = ChatMessage(role=role, content=content)
        updated_messages = session.messages + [message]

        now = datetime.utcnow().isoformat()

        await self.db.execute(
            """
            UPDATE chat_sessions
            SET messages_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (json.dumps([m.model_dump() for m in updated_messages]), now, session_id),
        )
        await self.db.commit()

        return message

    async def update_messages(
        self,
        session_id: str,
        messages: list[ChatMessage],
    ) -> bool:
        """Update all messages in a session."""
        now = datetime.utcnow().isoformat()

        result = await self.db.execute(
            """
            UPDATE chat_sessions
            SET messages_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (json.dumps([m.model_dump() for m in messages]), now, session_id),
        )
        await self.db.commit()

        return result.rowcount > 0

    async def delete(self, session_id: str) -> bool:
        """Delete a chat session."""
        cursor = await self.db.execute(
            "DELETE FROM chat_sessions WHERE id = ?",
            (session_id,),
        )
        await self.db.commit()
        return cursor.rowcount > 0

    async def list_by_job(self, job_id: str, limit: int = 50) -> list[ChatSession]:
        """List all chat sessions for a job."""
        cursor = await self.db.execute(
            """
            SELECT * FROM chat_sessions
            WHERE job_id = ?
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (job_id, limit),
        )

        rows = await cursor.fetchall()
        return [self._row_to_session(row) for row in rows]

    def _row_to_session(self, row: aiosqlite.Row) -> ChatSession:
        """Convert a database row to a ChatSession."""
        messages_data = json.loads(row["messages_json"] or "[]")
        messages = [ChatMessage(**m) for m in messages_data]

        return ChatSession(
            id=row["id"],
            variant_id=row["variant_id"],
            job_id=row["job_id"],
            messages=messages,
            llm_provider=LLMProvider(row["llm_provider"]),
            model=row["model"],
        )
