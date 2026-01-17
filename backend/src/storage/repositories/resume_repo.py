import json
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

import aiosqlite

from ...models.resume import Resume, ResumeCreate, ResumeUpdate, ContactInfo


class ResumeRepository:
    def __init__(self, db: aiosqlite.Connection):
        self.db = db

    async def create(self, data: ResumeCreate) -> Resume:
        """Create a new resume."""
        resume_id = str(uuid4())
        now = datetime.now(timezone.utc).isoformat()

        await self.db.execute(
            """
            INSERT INTO resumes (
                id, name, is_master, contact_json, summary,
                experience_json, education_json, skills_json,
                certifications_json, projects_json, source_job_id,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                data.name,
                1 if data.is_master else 0,
                data.contact.model_dump_json(),
                data.summary,
                json.dumps([exp.model_dump(mode='json') for exp in data.experience]),
                json.dumps([edu.model_dump(mode='json') for edu in data.education]),
                json.dumps([skill.model_dump(mode='json') for skill in data.skills]),
                json.dumps(data.certifications),
                json.dumps([proj.model_dump(mode='json') for proj in data.projects]),
                data.source_job_id,
                now,
                now,
            ),
        )
        await self.db.commit()

        return await self.get_by_id(resume_id)

    async def get_by_id(self, resume_id: str) -> Optional[Resume]:
        """Get a resume by ID."""
        cursor = await self.db.execute(
            "SELECT * FROM resumes WHERE id = ?", (resume_id,)
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return self._row_to_resume(row)

    async def get_master(self) -> Optional[Resume]:
        """Get the master resume."""
        cursor = await self.db.execute(
            "SELECT * FROM resumes WHERE is_master = 1 LIMIT 1"
        )
        row = await cursor.fetchone()
        if not row:
            return None
        return self._row_to_resume(row)

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Resume]:
        """List all resumes."""
        cursor = await self.db.execute(
            """
            SELECT * FROM resumes
            ORDER BY updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        rows = await cursor.fetchall()
        return [self._row_to_resume(row) for row in rows]

    async def update(self, resume_id: str, data: ResumeUpdate) -> Optional[Resume]:
        """Update a resume."""
        existing = await self.get_by_id(resume_id)
        if not existing:
            return None

        updates = []
        params = []

        if data.name is not None:
            updates.append("name = ?")
            params.append(data.name)
        if data.is_master is not None:
            # If setting this as master, unset other masters first
            if data.is_master:
                await self.db.execute("UPDATE resumes SET is_master = 0")
            updates.append("is_master = ?")
            params.append(1 if data.is_master else 0)
        if data.contact is not None:
            updates.append("contact_json = ?")
            params.append(data.contact.model_dump_json())
        if data.summary is not None:
            updates.append("summary = ?")
            params.append(data.summary)
        if data.experience is not None:
            updates.append("experience_json = ?")
            params.append(json.dumps([exp.model_dump(mode='json') for exp in data.experience]))
        if data.education is not None:
            updates.append("education_json = ?")
            params.append(json.dumps([edu.model_dump(mode='json') for edu in data.education]))
        if data.skills is not None:
            updates.append("skills_json = ?")
            params.append(json.dumps([skill.model_dump(mode='json') for skill in data.skills]))
        if data.certifications is not None:
            updates.append("certifications_json = ?")
            params.append(json.dumps(data.certifications))
        if data.projects is not None:
            updates.append("projects_json = ?")
            params.append(json.dumps([proj.model_dump(mode='json') for proj in data.projects]))

        if updates:
            updates.append("updated_at = ?")
            params.append(datetime.now(timezone.utc).isoformat())
            params.append(resume_id)

            await self.db.execute(
                f"UPDATE resumes SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await self.db.commit()

        return await self.get_by_id(resume_id)

    async def delete(self, resume_id: str) -> bool:
        """Delete a resume."""
        cursor = await self.db.execute(
            "DELETE FROM resumes WHERE id = ?", (resume_id,)
        )
        await self.db.commit()
        return cursor.rowcount > 0

    async def save_variant(self, resume: Resume) -> Resume:
        """Save a generated variant with its existing ID."""
        now = datetime.now(timezone.utc).isoformat()

        await self.db.execute(
            """
            INSERT OR REPLACE INTO resumes (
                id, name, is_master, contact_json, summary,
                experience_json, education_json, skills_json,
                certifications_json, projects_json, source_job_id,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resume.id,
                resume.name,
                0,  # Variants are never master
                resume.contact.model_dump_json(),
                resume.summary,
                json.dumps([exp.model_dump(mode='json') for exp in resume.experience]),
                json.dumps([edu.model_dump(mode='json') for edu in resume.education]),
                json.dumps([skill.model_dump(mode='json') for skill in resume.skills]),
                json.dumps(resume.certifications),
                json.dumps([proj.model_dump(mode='json') for proj in resume.projects]),
                resume.source_job_id,
                now,
                now,
            ),
        )
        await self.db.commit()

        return resume

    def _row_to_resume(self, row: aiosqlite.Row) -> Resume:
        """Convert database row to Resume model."""
        contact_data = json.loads(row["contact_json"])
        experience_data = json.loads(row["experience_json"])
        education_data = json.loads(row["education_json"])
        skills_data = json.loads(row["skills_json"])
        certifications_data = json.loads(row["certifications_json"])
        projects_data = json.loads(row["projects_json"])

        return Resume(
            id=row["id"],
            name=row["name"],
            is_master=bool(row["is_master"]),
            contact=ContactInfo(**contact_data),
            summary=row["summary"],
            experience=experience_data,
            education=education_data,
            skills=skills_data,
            certifications=certifications_data,
            projects=projects_data,
            source_job_id=row["source_job_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
