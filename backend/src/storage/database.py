import aiosqlite
from pathlib import Path
from typing import Optional

# Database file location
DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"
DB_PATH = DATA_DIR / "resumegen.db"


async def get_db() -> aiosqlite.Connection:
    """Get database connection."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(str(DB_PATH), timeout=30.0)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")
    return db


async def init_db():
    """Initialize database schema."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    db = await get_db()
    try:
        # Resumes table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                is_master INTEGER DEFAULT 0,
                contact_json TEXT NOT NULL,
                summary TEXT,
                experience_json TEXT DEFAULT '[]',
                education_json TEXT DEFAULT '[]',
                skills_json TEXT DEFAULT '[]',
                certifications_json TEXT DEFAULT '[]',
                projects_json TEXT DEFAULT '[]',
                source_job_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (source_job_id) REFERENCES jobs(id)
            )
        """)

        # Jobs table with full-text search
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                url TEXT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                salary_range TEXT,
                job_type TEXT,
                remote TEXT,
                description TEXT NOT NULL,
                requirements_json TEXT DEFAULT '[]',
                nice_to_have_json TEXT DEFAULT '[]',
                responsibilities_json TEXT DEFAULT '[]',
                keywords_json TEXT DEFAULT '[]',
                skills_required_json TEXT DEFAULT '[]',
                benefits_json TEXT DEFAULT '{}',
                raw_html TEXT,
                scraped_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Full-text search for jobs
        await db.commit()

        await db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS jobs_fts USING fts5(
                title, company, description, content=jobs, content_rowid=rowid
            )
        """)

        await db.execute("""
            CREATE TRIGGER IF NOT EXISTS jobs_ai AFTER INSERT ON jobs BEGIN
                INSERT INTO jobs_fts(rowid, title, company, description)
                VALUES (NEW.rowid, NEW.title, NEW.company, NEW.description);
            END
        """)

        await db.execute("""
            CREATE TRIGGER IF NOT EXISTS jobs_ad AFTER DELETE ON jobs BEGIN
                INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description)
                VALUES ('delete', OLD.rowid, OLD.title, OLD.company, OLD.description);
            END
        """)

        await db.execute("""
            CREATE TRIGGER IF NOT EXISTS jobs_au AFTER UPDATE ON jobs BEGIN
                INSERT INTO jobs_fts(jobs_fts, rowid, title, company, description)
                VALUES ('delete', OLD.rowid, OLD.title, OLD.company, OLD.description);
                INSERT INTO jobs_fts(rowid, title, company, description)
                VALUES (NEW.rowid, NEW.title, NEW.company, NEW.description);
            END
        """)

        try:
            await db.execute("ALTER TABLE jobs ADD COLUMN benefits_json TEXT DEFAULT '{}'")
        except aiosqlite.OperationalError:
            pass  # Column already exists

        await db.commit()

        # Documents table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                doc_type TEXT NOT NULL,
                file_path TEXT,
                content TEXT,
                summary TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT
            )
        """)

        # Migration: add updated_at column if missing
        try:
            await db.execute("ALTER TABLE documents ADD COLUMN updated_at TEXT")
        except aiosqlite.OperationalError:
            pass  # Column already exists

        # Generations history
        await db.execute("""
            CREATE TABLE IF NOT EXISTS generations (
                id TEXT PRIMARY KEY,
                master_resume_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                llm_provider TEXT NOT NULL,
                model TEXT NOT NULL,
                variants_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (master_resume_id) REFERENCES resumes(id),
                FOREIGN KEY (job_id) REFERENCES jobs(id)
            )
        """)

        # Chat sessions
        await db.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id TEXT PRIMARY KEY,
                variant_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                llm_provider TEXT NOT NULL,
                model TEXT NOT NULL,
                messages_json TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # LLM settings
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        await db.commit()
        print(f"Database initialized at {DB_PATH}")
    finally:
        await db.close()


async def close_db(db: aiosqlite.Connection):
    """Close database connection."""
    await db.close()
