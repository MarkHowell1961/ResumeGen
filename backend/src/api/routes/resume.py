from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Form
from pydantic import BaseModel
import json
import os
import uuid
from datetime import datetime, date

from ...models import Resume, ResumeCreate, ResumeUpdate, ContactInfo
from ...storage.database import get_db
from ...storage.repositories.resume_repo import ResumeRepository

router = APIRouter()


RESUME_EXTRACTION_PROMPT = """You are a resume parser. Extract structured information from this resume text and return only valid JSON.

## Output Format:
{{
    "name": "Full name",
    "email": "email@example.com",
    "phone": "phone number or null",
    "location": "location or null",
    "linkedin": "LinkedIn URL or null",
    "github": "GitHub URL or null",
    "website": "website or null",
    "summary": "professional summary or empty string",
    "experience": [
        {{
            "company": "company name",
            "title": "job title",
            "location": "location or null",
            "start_date": "YYYY-MM-DD or null",
            "end_date": "YYYY-MM-DD or null (null means current position)",
            "description": "job description or empty string",
            "achievements": ["achievement 1", "achievement 2"]
        }}
    ],
    "education": [
        {{
            "institution": "school name",
            "degree": "degree type (BS, MS, PhD, etc.)",
            "field": "field of study or null",
            "graduation_date": "YYYY-MM-DD or null",
            "gpa": "GPA or null"
        }}
    ],
    "skills": [
        {{"name": "skill name", "category": "Programming|Language|Framework|Tool|Database|OS|other"}}
    ],
    "certifications": ["certification name 1", "certification name 2"],
    "projects": [
        {{
            "name": "project name",
            "description": "project description",
            "technologies": ["tech1", "tech2"],
            "url": "project URL or null",
            "highlights": ["highlight 1", "highlight 2"]
        }}
    ]
}}

## Rules:
- Return ONLY valid JSON, no markdown
- Use null for missing fields
- For dates, use YYYY-MM-DD format
- Categorize skills appropriately
- Extract all achievements as bullet points
"""


class PDFParseRequest(BaseModel):
    is_master: bool = False


def _parse_llm_response(response: str) -> dict:
    """Parse LLM response into JSON."""
    json_str = response.strip()
    if json_str.startswith("```json"):
        json_str = json_str[7:]
    elif json_str.startswith("```"):
        json_str = json_str[3:]
    if json_str.endswith("```"):
        json_str = json_str[:-3]
    json_str = json_str.strip()
    return json.loads(json_str)


@router.post("/upload-pdf")
async def upload_resume_pdf(
    file: UploadFile = File(...),
    name: str = Form(...),
    is_master: bool = Form(False),
):
    """Upload a PDF resume, parse it with LLM, and create a resume."""

    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Save uploaded file temporarily
    import tempfile

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name

        # Extract text from PDF
        try:
            import pypdf

            reader = pypdf.PdfReader(temp_path)
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            full_text = "\n\n".join(text_parts)

            if not full_text.strip():
                raise HTTPException(status_code=400, detail="Could not extract text from PDF")

        except ImportError:
            raise HTTPException(
                status_code=500, detail="PDF parsing library not installed. Run: pip install pypdf"
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {str(e)}")

        # Use LLM to parse the resume text with fallback providers
        extracted_data = None
        last_error = None

        providers_to_try = [
            ("opencode-zen", "grok-code"),
            ("opencode-zen", "big-pickle"),
            ("openrouter", "anthropic/claude-3-5-sonnet-20241022"),
            ("openrouter", "openai/gpt-4o"),
        ]

        for provider_name, model in providers_to_try:
            try:
                from ...core.llm import get_provider

                llm = get_provider(provider_name)
                if not await llm.is_available():
                    continue

                response = await llm.generate(
                    prompt=f"Extract this resume into structured JSON:\n\n{full_text[:12000]}",
                    model=model,
                    max_tokens=8000,
                )

                extracted_data = _parse_llm_response(response)
                break

            except json.JSONDecodeError as e:
                last_error = f"{provider_name}: Failed to parse LLM response: {str(e)}"
                continue
            except Exception as e:
                last_error = f"{provider_name}: {str(e)}"
                continue

        if extracted_data is None:
            raise HTTPException(
                status_code=500,
                detail=f"LLM parsing failed. All providers failed. Last error: {last_error}",
            )

        # Build Resume model from parsed data
        contact = ContactInfo(
            name=extracted_data.get("name") or "Unknown",
            email=extracted_data.get("email") or "",
            phone=extracted_data.get("phone"),
            location=extracted_data.get("location"),
            linkedin=extracted_data.get("linkedin"),
            github=extracted_data.get("github"),
            website=extracted_data.get("website"),
        )

        # Convert date formats
        def parse_date(date_input):
            if not date_input:
                return None
            if isinstance(date_input, str):
                return date_input[:10] if len(date_input) >= 10 else date_input
            return None

        experience = []
        for exp in extracted_data.get("experience", []):
            if isinstance(exp, dict):
                start = parse_date(exp.get("start_date")) if exp.get("start_date") else date.today()
                experience.append(
                    {
                        "company": exp.get("company") or "",
                        "title": exp.get("title") or "",
                        "location": exp.get("location"),
                        "start_date": start,
                        "end_date": parse_date(exp.get("end_date"))
                        if exp.get("end_date")
                        else None,
                        "description": exp.get("description") or "",
                        "achievements": exp.get("achievements") or [],
                    }
                )
            else:
                experience.append(
                    {
                        "company": str(exp),
                        "title": "",
                        "location": None,
                        "start_date": date.today(),
                        "end_date": None,
                        "description": "",
                        "achievements": [],
                    }
                )

        education = []
        for edu in extracted_data.get("education", []):
            if isinstance(edu, dict):
                grad_date = (
                    parse_date(edu.get("graduation_date"))
                    if edu.get("graduation_date")
                    else date.today()
                )
                education.append(
                    {
                        "institution": edu.get("institution") or "",
                        "degree": edu.get("degree") or "",
                        "field": edu.get("field") or "",
                        "graduation_date": grad_date,
                        "gpa": edu.get("gpa"),
                    }
                )
            else:
                education.append(
                    {
                        "institution": str(edu),
                        "degree": "",
                        "field": "",
                        "graduation_date": date.today(),
                        "gpa": None,
                    }
                )

        skills = []
        for skill in extracted_data.get("skills", []):
            if isinstance(skill, dict):
                skills.append(
                    {
                        "name": skill.get("name") or "",
                        "category": skill.get("category") or "other",
                    }
                )
            else:
                skills.append(
                    {
                        "name": str(skill),
                        "category": "other",
                    }
                )

        certifications = extracted_data.get("certifications") or []
        projects = []
        for proj in extracted_data.get("projects", []):
            if isinstance(proj, dict):
                projects.append(
                    {
                        "name": proj.get("name") or "",
                        "description": proj.get("description") or "",
                        "technologies": proj.get("technologies") or [],
                        "url": proj.get("url"),
                        "highlights": proj.get("highlights") or [],
                    }
                )
            else:
                projects.append(
                    {
                        "name": str(proj),
                        "description": "",
                        "technologies": [],
                        "url": None,
                        "highlights": [],
                    }
                )

        resume_create = ResumeCreate(
            name=name,
            is_master=is_master,
            contact=contact,
            summary=extracted_data.get("summary") or "",
            experience=experience,
            education=education,
            skills=skills,
            certifications=certifications,
            projects=projects,
        )

        # Create resume in database
        repo = await get_repo()

        # If setting as master, unset existing master
        if is_master:
            existing_master = await repo.get_master()
            if existing_master:
                await repo.update(existing_master.id, ResumeUpdate(is_master=False))

        created = await repo.create(resume_create)

        return {
            "resume": created,
            "message": "Resume uploaded and parsed successfully",
            "extracted_fields": {
                "name": extracted_data.get("name"),
                "email": extracted_data.get("email"),
                "experience_count": len(experience),
                "education_count": len(education),
                "skills_count": len(skills),
            },
        }

    finally:
        # Clean up temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass


async def get_repo() -> ResumeRepository:
    """Get a resume repository instance."""
    db = await get_db()
    return ResumeRepository(db)


@router.get("/", response_model=list[Resume])
async def list_resumes(
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
):
    """List all resumes."""
    repo = await get_repo()
    return await repo.list_all(limit=limit, offset=offset)


@router.get("/master", response_model=Resume | None)
async def get_master_resume():
    """Get the master resume."""
    repo = await get_repo()
    return await repo.get_master()


@router.get("/{resume_id}", response_model=Resume)
async def get_resume(resume_id: str):
    """Get a specific resume by ID."""
    repo = await get_repo()
    resume = await repo.get_by_id(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.post("/", response_model=Resume, status_code=201)
async def create_resume(resume: ResumeCreate):
    """Create a new resume."""
    repo = await get_repo()

    # If this is being set as master, ensure only one master exists
    if resume.is_master:
        existing_master = await repo.get_master()
        if existing_master:
            # Unset existing master
            await repo.update(existing_master.id, ResumeUpdate(is_master=False))

    return await repo.create(resume)


@router.put("/{resume_id}", response_model=Resume)
async def update_resume(resume_id: str, resume: ResumeUpdate):
    """Update an existing resume."""
    repo = await get_repo()
    updated = await repo.update(resume_id, resume)
    if not updated:
        raise HTTPException(status_code=404, detail="Resume not found")
    return updated


@router.delete("/{resume_id}", status_code=204)
async def delete_resume(resume_id: str):
    """Delete a resume."""
    repo = await get_repo()
    deleted = await repo.delete(resume_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Resume not found")


@router.post("/{resume_id}/duplicate", response_model=Resume)
async def duplicate_resume(resume_id: str, new_name: str = Query(...)):
    """Duplicate an existing resume with a new name."""
    repo = await get_repo()
    original = await repo.get_by_id(resume_id)
    if not original:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Create a copy with new name, not as master
    create_data = ResumeCreate(
        name=new_name,
        is_master=False,
        contact=original.contact,
        summary=original.summary,
        experience=original.experience,
        education=original.education,
        skills=original.skills,
        certifications=original.certifications,
        projects=original.projects,
        source_job_id=original.source_job_id,
    )
    return await repo.create(create_data)
