from fastapi import APIRouter, HTTPException, Query
import logging

from ...models import (
    JobDescription,
    JobParseRequest,
    JobParseResponse,
    JobManualInput,
    LLMJobParseRequest,
    LLMJobParseResponse,
)
from ...storage.database import get_db
from ...storage.repositories.job_repo import JobRepository
from ...core.scraper import parse_job_url
from ...core.llm.llm_url_analyzer import create_llm_url_analyzer

logger = logging.getLogger(__name__)

router = APIRouter()


async def get_repo() -> JobRepository:
    """Get a job repository instance."""
    db = await get_db()
    return JobRepository(db)


@router.get("/", response_model=list[JobDescription])
async def list_jobs(
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
):
    """List all saved job descriptions."""
    repo = await get_repo()
    return await repo.list_all(limit=limit, offset=offset)


@router.get("/search")
async def search_jobs(
    q: str = Query(..., min_length=1),
    limit: int = Query(default=20, le=100),
):
    """Full-text search across job descriptions."""
    repo = await get_repo()
    jobs = await repo.search(q, limit=limit)
    return {
        "query": q,
        "count": len(jobs),
        "jobs": jobs,
    }


@router.get("/by-company")
async def jobs_by_company(
    company: str = Query(..., min_length=1),
    limit: int = Query(default=20, le=100),
):
    """Search jobs by company name."""
    repo = await get_repo()
    jobs = await repo.search_by_company(company, limit=limit)
    return {
        "company": company,
        "count": len(jobs),
        "jobs": jobs,
    }


@router.get("/stats")
async def job_stats():
    """Get job statistics."""
    repo = await get_repo()
    total = await repo.count()
    recent = await repo.get_recent(days=7, limit=10)
    return {
        "total_jobs": total,
        "recent_count": len(recent),
        "recent_jobs": recent,
    }


@router.get("/{job_id}", response_model=JobDescription)
async def get_job(job_id: str):
    """Get a specific job description by ID."""
    repo = await get_repo()
    job = await repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/parse", response_model=JobParseResponse)
async def parse_job_url_endpoint(request: JobParseRequest):
    """Parse a job description from a URL.

    Fetches the page using a headless browser, extracts job information
    using heuristics and structured data (JSON-LD).

    Returns the parsed job along with a confidence score and any warnings.
    """
    url = str(request.url)

    # Check if we already have this job
    repo = await get_repo()
    existing = await repo.get_by_url(url)
    if existing:
        return JobParseResponse(
            job=existing,
            confidence=1.0,
            warnings=["Job already exists in database"],
        )

    try:
        # Parse the job
        result = await parse_job_url(url)

        # Save to database if confidence is reasonable
        if result.confidence >= 0.3:
            result.job = await repo.create(result.job)

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse job URL: {str(e)}",
        )


@router.post("/llm-parse", response_model=LLMJobParseResponse)
async def parse_job_with_llm(request: LLMJobParseRequest):
    """Parse a job URL using LLM with URL browsing capability.

    Uses OpenCode CLI with MiniMax m2.1 Zen model to visit and analyze
    the job posting URL directly. Falls back to heuristic scraping if LLM fails.

    Returns the parsed job along with confidence score and AI notes.
    """
    url = str(request.url)
    provider = request.provider if request.provider else "opencode-zen"

    repo = await get_repo()
    existing = await repo.get_by_url(url)
    if existing:
        return LLMJobParseResponse(
            job=existing,
            confidence=1.0,
            extraction_method="llm-url-analysis",
            ai_notes="Job already exists in database",
            warnings=["Job already exists in database"],
        )

    try:
        logger.info(f"Starting LLM analysis for: {url} with provider: {provider}")
        analyzer = create_llm_url_analyzer()
        result = await analyzer.analyze_url(url, provider=provider)

        logger.info(f"LLM analysis complete: confidence={result.confidence:.2%}")

        if result.confidence >= 0.3:
            result.job = await repo.create(result.job)

        return LLMJobParseResponse(
            job=result.job,
            confidence=result.confidence,
            extraction_method=result.extraction_method,
            ai_notes=result.notes,
            warnings=[],
        )

    except Exception as e:
        logger.warning(f"LLM analysis failed: {e}, falling back to heuristic scraping")
        try:
            result = await parse_job_url(url)
            if result.confidence >= 0.3:
                result.job = await repo.create(result.job)
            return JobParseResponse(
                job=result.job,
                confidence=result.confidence,
                warnings=["LLM analysis failed, used heuristic fallback"] + result.warnings,
            )
        except Exception as fallback_error:
            raise HTTPException(
                status_code=500,
                detail=f"Both LLM and heuristic parsing failed: {str(fallback_error)}",
            )


@router.post("/manual", response_model=JobDescription, status_code=201)
async def create_manual_job(data: JobManualInput):
    """Manually create a job description (fallback when scraping fails)."""
    repo = await get_repo()
    job = await repo.create_from_manual(data)
    return job


@router.delete("/{job_id}", status_code=204)
async def delete_job(job_id: str):
    """Delete a saved job description."""
    repo = await get_repo()
    deleted = await repo.delete(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")


@router.put("/{job_id}", response_model=JobDescription)
async def update_job(job_id: str, job: JobDescription):
    """Update a job description."""
    repo = await get_repo()
    existing = await repo.get_by_id(job_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Job not found")

    updated_job = JobDescription(
        id=job_id,
        url=job.url,
        title=job.title,
        company=job.company,
        location=job.location,
        salary_range=job.salary_range,
        job_type=job.job_type,
        remote=job.remote,
        description=job.description,
        requirements=job.requirements,
        nice_to_have=job.nice_to_have,
        responsibilities=job.responsibilities,
        keywords=job.keywords,
        skills_required=job.skills_required,
        benefits=job.benefits,
        raw_html=job.raw_html,
        scraped_at=existing.scraped_at,
    )

    result = await repo.update(job_id, updated_job)
    if not result:
        raise HTTPException(status_code=500, detail="Failed to update job")

    return result


@router.get("/{job_id}/keywords", response_model=list[str])
async def extract_keywords(job_id: str):
    """Get extracted keywords from a job description."""
    repo = await get_repo()
    job = await repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Combine skills and keywords
    all_keywords = list(set(job.skills_required + job.keywords))
    return all_keywords


@router.post("/{job_id}/reparse", response_model=JobParseResponse)
async def reparse_job(job_id: str):
    """Re-parse a job from its original URL (refresh data)."""
    repo = await get_repo()
    job = await repo.get_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.url:
        raise HTTPException(
            status_code=400,
            detail="Job has no URL to re-parse",
        )

    try:
        # Delete old job
        await repo.delete(job_id)

        # Parse again
        result = await parse_job_url(job.url)

        # Save new version
        if result.confidence >= 0.3:
            result.job = await repo.create(result.job)

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to re-parse job: {str(e)}",
        )
