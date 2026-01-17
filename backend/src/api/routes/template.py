from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

from ...models import Resume
from ...templates import get_template, list_templates, get_default_template
from ...storage.database import get_db
from ...storage.repositories.resume_repo import ResumeRepository

router = APIRouter()


async def get_repo() -> ResumeRepository:
    """Get a resume repository instance."""
    db = await get_db()
    return ResumeRepository(db)


@router.get("/", response_model=list[dict])
async def list_available_templates():
    """List all available resume templates."""
    return list_templates()


@router.get("/{template_id}")
async def get_template_info(template_id: str):
    """Get information about a specific template."""
    try:
        template = get_template(template_id)
        return template.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{template_id}/preview", response_class=HTMLResponse)
async def preview_template(template_id: str):
    """Preview a template with sample data."""
    try:
        template = get_template(template_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Create sample resume data for preview
    sample_resume = Resume(
        id="sample",
        name="Sample Resume",
        is_master=False,
        contact={
            "name": "Jane Smith",
            "email": "jane.smith@email.com",
            "phone": "(555) 123-4567",
            "location": "San Francisco, CA",
            "linkedin": "https://linkedin.com/in/janesmith",
            "github": "https://github.com/janesmith",
            "website": "https://janesmith.dev",
        },
        summary="Experienced software engineer with 8+ years of expertise in full-stack development, cloud architecture, and team leadership. Passionate about building scalable solutions and mentoring junior developers.",
        experience=[
            {
                "company": "Tech Corp",
                "title": "Senior Software Engineer",
                "location": "San Francisco, CA",
                "start_date": "2021-03-01",
                "end_date": None,
                "description": "Lead engineer for the platform team, responsible for core infrastructure.",
                "achievements": [
                    "Reduced API latency by 40% through query optimization and caching strategies",
                    "Led migration from monolith to microservices, improving deployment frequency by 300%",
                    "Mentored 5 junior developers, helping 2 achieve promotions",
                ],
            },
            {
                "company": "StartupXYZ",
                "title": "Software Engineer",
                "location": "Remote",
                "start_date": "2018-06-01",
                "end_date": "2021-02-28",
                "description": "Full-stack developer working on customer-facing applications.",
                "achievements": [
                    "Built real-time collaboration features used by 50K+ daily users",
                    "Implemented CI/CD pipeline reducing deployment time from hours to minutes",
                ],
            },
        ],
        education=[
            {
                "institution": "University of California, Berkeley",
                "degree": "Bachelor of Science",
                "field": "Computer Science",
                "graduation_date": "2018-05-15",
                "gpa": 3.8,
                "honors": "Magna Cum Laude",
            },
        ],
        skills=[
            {"name": "Python", "category": "programming", "level": "expert"},
            {"name": "TypeScript", "category": "programming", "level": "expert"},
            {"name": "Go", "category": "programming", "level": "intermediate"},
            {"name": "PostgreSQL", "category": "database", "level": "expert"},
            {"name": "Redis", "category": "database", "level": "advanced"},
            {"name": "AWS", "category": "cloud", "level": "advanced"},
            {"name": "Docker", "category": "devops", "level": "expert"},
            {"name": "Kubernetes", "category": "devops", "level": "intermediate"},
        ],
        certifications=[
            "AWS Solutions Architect - Professional",
            "Certified Kubernetes Administrator (CKA)",
        ],
        projects=[
            {
                "name": "Open Source CLI Tool",
                "description": "A command-line tool for automating development workflows.",
                "url": "https://github.com/janesmith/dev-cli",
                "technologies": ["Python", "Click", "Rich"],
                "highlights": [
                    "500+ GitHub stars",
                    "Used by 3 Fortune 500 companies",
                ],
            },
        ],
    )

    return template.render_html(sample_resume)


@router.post("/render", response_class=HTMLResponse)
async def render_resume(
    resume: Resume,
    template_id: str = Query(default="ats_classic"),
):
    """Render a resume with the specified template."""
    try:
        template = get_template(template_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return template.render_html(resume)


@router.get("/render/{resume_id}", response_class=HTMLResponse)
async def render_stored_resume(
    resume_id: str,
    template_id: str = Query(default="ats_classic"),
):
    """Render a stored resume with the specified template."""
    repo = await get_repo()
    resume = await repo.get_by_id(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        template = get_template(template_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return template.render_html(resume)


@router.get("/render/master", response_class=HTMLResponse)
async def render_master_resume(
    template_id: str = Query(default="ats_classic"),
):
    """Render the master resume with the specified template."""
    repo = await get_repo()
    resume = await repo.get_master()
    if not resume:
        raise HTTPException(status_code=404, detail="No master resume found")

    try:
        template = get_template(template_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return template.render_html(resume)
