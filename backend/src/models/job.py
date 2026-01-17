from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class JobBenefits(BaseModel):
    health_insurance: dict | None = None
    retirement: dict | None = None
    time_off: dict | None = None
    other: list[str] = Field(default_factory=list)


class JobDescription(BaseModel):
    """Parsed job description data model."""

    id: str
    url: str
    title: str
    company: str
    location: str | None = None
    salary_range: str | None = None
    job_type: str | None = None
    remote: str | None = None

    description: str
    requirements: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)

    keywords: list[str] = Field(default_factory=list)
    skills_required: list[str] = Field(default_factory=list)

    benefits: JobBenefits | None = None

    raw_html: str | None = None
    scraped_at: datetime = Field(default_factory=datetime.now)


class JobParseRequest(BaseModel):
    """Request to parse a job URL."""

    url: HttpUrl
    use_llm_fallback: bool = True
    force_llm: bool = False


class JobParseResponse(BaseModel):
    """Response from job parsing."""

    job: JobDescription
    confidence: float = 1.0
    warnings: list[str] = Field(default_factory=list)


class JobManualInput(BaseModel):
    """Manual job description input (fallback when scraping fails)."""

    title: str
    company: str
    description: str
    url: str | None = None
    location: str | None = None
    requirements: list[str] = Field(default_factory=list)


class LLMJobParseRequest(BaseModel):
    """Request to parse a job URL using LLM URL analysis."""

    url: HttpUrl
    provider: str = "opencode"  # "opencode" or "openrouter"
    model: str = "auto"  # Model name or "auto" for best available


class LLMJobParseResponse(BaseModel):
    """Response from LLM-based job URL analysis."""

    job: JobDescription
    confidence: float
    extraction_method: str = "llm-url-analysis"
    ai_notes: str | None = None
    warnings: list[str] = Field(default_factory=list)
