import json
from datetime import datetime
from typing import Optional

import aiosqlite

from ...models.document import ReferenceDocument, DocumentType, DocumentUpload


class DocumentRepository:
    """Repository for reference document CRUD operations."""

    def __init__(self, db: aiosqlite.Connection):
        self.db = db

    async def create(self, doc: ReferenceDocument) -> ReferenceDocument:
        """Create a new reference document."""
        now = datetime.utcnow().isoformat()

        await self.db.execute(
            """
            INSERT INTO documents (
                id, name, doc_type, file_path, content, summary, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc.id,
                doc.name,
                doc.document_type.value,
                doc.file_path,
                doc.content,
                doc.summary,
                now,
            ),
        )
        await self.db.commit()
        return doc

    async def get_by_id(self, doc_id: str) -> Optional[ReferenceDocument]:
        """Get a document by ID."""
        cursor = await self.db.execute(
            "SELECT * FROM documents WHERE id = ?",
            (doc_id,),
        )
        row = await cursor.fetchone()

        if not row:
            return None

        return self._row_to_document(row)

    async def list_all(
        self,
        doc_type: DocumentType | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ReferenceDocument]:
        """List all documents, optionally filtered by type."""
        if doc_type:
            cursor = await self.db.execute(
                """
                SELECT * FROM documents
                WHERE doc_type = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (doc_type.value, limit, offset),
            )
        else:
            cursor = await self.db.execute(
                """
                SELECT * FROM documents
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )

        rows = await cursor.fetchall()
        return [self._row_to_document(row) for row in rows]

    async def list_by_ids(self, doc_ids: list[str]) -> list[ReferenceDocument]:
        """Get multiple documents by their IDs."""
        if not doc_ids:
            return []

        placeholders = ",".join("?" * len(doc_ids))
        cursor = await self.db.execute(
            f"SELECT * FROM documents WHERE id IN ({placeholders})",
            doc_ids,
        )

        rows = await cursor.fetchall()
        return [self._row_to_document(row) for row in rows]

    async def update(
        self,
        doc_id: str,
        name: str | None = None,
        summary: str | None = None,
    ) -> Optional[ReferenceDocument]:
        """Update a document's metadata."""
        updates = []
        params = []

        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if summary is not None:
            updates.append("summary = ?")
            params.append(summary)

        if not updates:
            return await self.get_by_id(doc_id)

        updates.append("updated_at = ?")
        params.append(datetime.utcnow().isoformat())
        params.append(doc_id)

        await self.db.execute(
            f"""
            UPDATE documents
            SET {", ".join(updates)}
            WHERE id = ?
            """,
            params,
        )
        await self.db.commit()

        return await self.get_by_id(doc_id)

    async def delete(self, doc_id: str) -> bool:
        """Delete a document by ID. Returns True if deleted."""
        cursor = await self.db.execute(
            "DELETE FROM documents WHERE id = ?",
            (doc_id,),
        )
        await self.db.commit()
        return cursor.rowcount > 0

    async def count(self, doc_type: DocumentType | None = None) -> int:
        """Count documents, optionally filtered by type."""
        if doc_type:
            cursor = await self.db.execute(
                "SELECT COUNT(*) FROM documents WHERE doc_type = ?",
                (doc_type.value,),
            )
        else:
            cursor = await self.db.execute("SELECT COUNT(*) FROM documents")

        row = await cursor.fetchone()
        return row[0] if row else 0

    def _row_to_document(self, row: aiosqlite.Row) -> ReferenceDocument:
        """Convert a database row to a ReferenceDocument."""
        return ReferenceDocument(
            id=row["id"],
            name=row["name"],
            document_type=DocumentType(row["doc_type"]),
            file_path=row["file_path"],
            content=row["content"] or "",
            summary=row["summary"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
            if row["updated_at"]
            else datetime.utcnow(),
        )
