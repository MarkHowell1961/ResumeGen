import json
from datetime import datetime, timedelta
from typing import Optional

import aiosqlite

from ...models.job import JobDescription, JobManualInput


class JobRepository:
    """Repository for job description CRUD operations."""

    def __init__(self, db: aiosqlite.Connection):
        self.db = db

    async def create(self, job: JobDescription) -> JobDescription:
        """Create a new job description."""
        now = datetime.utcnow().isoformat()

        benefits_json = job.model_dump_json(
            exclude_none=True,
            exclude={
                "id",
                "url",
                "title",
                "company",
                "location",
                "salary_range",
                "job_type",
                "remote",
                "description",
                "requirements",
                "nice_to_have",
                "responsibilities",
                "keywords",
                "skills_required",
                "raw_html",
                "scraped_at",
            },
        )

        await self.db.execute(
            """
            INSERT INTO jobs (
                id, url, title, company, location, salary_range, job_type, remote,
                description, requirements_json, nice_to_have_json,
                responsibilities_json, keywords_json, skills_required_json,
                benefits_json, raw_html, scraped_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job.id,
                job.url,
                job.title,
                job.company,
                job.location,
                job.salary_range,
                job.job_type,
                job.remote,
                job.description,
                json.dumps(job.requirements),
                json.dumps(job.nice_to_have),
                json.dumps(job.responsibilities),
                json.dumps(job.keywords),
                json.dumps(job.skills_required),
                json.dumps(job.benefits.model_dump() if job.benefits else {}),
                job.raw_html,
                job.scraped_at.isoformat(),
                now,
            ),
        )
        await self.db.commit()

        return await self.get_by_id(job.id)

    async def create_from_manual(self, data: JobManualInput) -> JobDescription:
        """Create a job from manual input."""
        import uuid

        job = JobDescription(
            id=str(uuid.uuid4()),
            url=data.url or "",
            title=data.title,
            company=data.company,
            location=data.location,
            description=data.description,
            requirements=data.requirements,
            scraped_at=datetime.now(),
        )

        return await self.create(job)

    async def get_by_id(self, job_id: str) -> JobDescription | None:
        """Get a job by ID."""
        cursor = await self.db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return self._row_to_job(row)

    async def get_by_url(self, url: str) -> Optional[JobDescription]:
        """Get a job by URL (to check for duplicates)."""
        cursor = await self.db.execute("SELECT * FROM jobs WHERE url = ?", (url,))
        row = await cursor.fetchone()
        if not row:
            return None
        return self._row_to_job(row)

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[JobDescription]:
        """List all jobs, most recent first."""
        cursor = await self.db.execute(
            """
            SELECT * FROM jobs
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        rows = await cursor.fetchall()
        return [self._row_to_job(row) for row in rows]

    async def search(self, query: str, limit: int = 20) -> list[JobDescription]:
        """Full-text search across jobs."""
        cursor = await self.db.execute(
            """
            SELECT jobs.* FROM jobs
            JOIN jobs_fts ON jobs.rowid = jobs_fts.rowid
            WHERE jobs_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (query, limit),
        )
        rows = await cursor.fetchall()
        return [self._row_to_job(row) for row in rows]

    async def search_by_company(self, company: str, limit: int = 20) -> list[JobDescription]:
        """Search jobs by company name."""
        cursor = await self.db.execute(
            """
            SELECT * FROM jobs
            WHERE company LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (f"%{company}%", limit),
        )
        rows = await cursor.fetchall()
        return [self._row_to_job(row) for row in rows]

    async def search_by_skills(self, skills: list[str], limit: int = 20) -> list[JobDescription]:
        """Search jobs by required skills."""
        # Build a query that matches any of the skills
        skill_conditions = " OR ".join("skills_required_json LIKE ?" for _ in skills)
        params = [f"%{skill}%" for skill in skills]
        params.append(limit)

        cursor = await self.db.execute(
            f"""
            SELECT * FROM jobs
            WHERE {skill_conditions}
            ORDER BY created_at DESC
            LIMIT ?
            """,
            params,
        )
        rows = await cursor.fetchall()
        return [self._row_to_job(row) for row in rows]

    async def delete(self, job_id: str) -> bool:
        """Delete a job."""
        cursor = await self.db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        await self.db.commit()
        return cursor.rowcount > 0

    async def count(self) -> int:
        """Count total jobs."""
        cursor = await self.db.execute("SELECT COUNT(*) FROM jobs")
        row = await cursor.fetchone()
        return row[0] if row else 0

    async def get_recent(self, days: int = 7, limit: int = 50) -> list[JobDescription]:
        """Get jobs from the last N days."""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        cursor = await self.db.execute(
            """
            SELECT * FROM jobs
            WHERE created_at >= ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (cutoff, limit),
        )
        rows = await cursor.fetchall()
        return [self._row_to_job(row) for row in rows]

    def _row_to_job(self, row: aiosqlite.Row) -> JobDescription:
        """Convert database row to JobDescription model."""
        benefits_data = row["benefits_json"] if "benefits_json" in row else "{}"
        benefits = None
        try:
            benefits_dict = json.loads(benefits_data) if benefits_data else {}
            if benefits_dict:
                benefits = JobBenefits(**benefits_dict)
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

        return JobDescription(
            id=row["id"],
            url=row["url"],
            title=row["title"],
            company=row["company"],
            location=row["location"],
            salary_range=row["salary_range"],
            job_type=row["job_type"],
            remote=row["remote"],
            description=row["description"],
            requirements=json.loads(row["requirements_json"]),
            nice_to_have=json.loads(row["nice_to_have_json"]),
            responsibilities=json.loads(row["responsibilities_json"]),
            keywords=json.loads(row["keywords_json"]),
            skills_required=json.loads(row["skills_required_json"]),
            benefits=benefits,
            raw_html=row["raw_html"],
            scraped_at=datetime.fromisoformat(row["scraped_at"]),
        )

    async def update(self, job_id: str, job: JobDescription) -> JobDescription | None:
        """Update a job description."""
        benefits_json = json.dumps(job.benefits.model_dump() if job.benefits else {})

        cursor = await self.db.execute(
            """
            UPDATE jobs SET
                url = ?,
                title = ?,
                company = ?,
                location = ?,
                salary_range = ?,
                job_type = ?,
                remote = ?,
                description = ?,
                requirements_json = ?,
                nice_to_have_json = ?,
                responsibilities_json = ?,
                keywords_json = ?,
                skills_required_json = ?,
                benefits_json = ?
            WHERE id = ?
            """,
            (
                job.url,
                job.title,
                job.company,
                job.location,
                job.salary_range,
                job.job_type,
                job.remote,
                job.description,
                json.dumps(job.requirements),
                json.dumps(job.nice_to_have),
                json.dumps(job.responsibilities),
                json.dumps(job.keywords),
                json.dumps(job.skills_required),
                benefits_json,
                job_id,
            ),
        )
        await self.db.commit()

        if cursor.rowcount == 0:
            return None

        return await self.get_by_id(job_id)
