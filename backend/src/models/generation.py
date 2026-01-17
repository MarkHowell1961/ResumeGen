from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from .resume import Resume


class VariantFocus(str, Enum):
    """Focus area for resume variant generation."""

    KEYWORD_MATCH = "keyword_match"  # Maximize keyword overlap with job
    EXPERIENCE_HIGHLIGHT = "experience_highlight"  # Emphasize relevant experience
    SKILLS_EMPHASIS = "skills_emphasis"  # Lead with matching skills
    ACHIEVEMENT_FOCUS = "achievement_focus"  # Quantified achievements
    BALANCED = "balanced"  # Equal weight to all factors


class ResumeVariant(BaseModel):
    """A generated resume variant."""

    id: str
    resume: Resume
    focus: VariantFocus
    match_score: float | None = None  # 0-100 estimated match with job
    highlights: list[str] = Field(default_factory=list)  # Key changes from master


class GenerationRequest(BaseModel):
    """Request to generate tailored resume variants."""

    master_resume_id: str
    job_id: str
    document_ids: list[str] = Field(default_factory=list)  # Reference docs to include
    llm_provider: str  # "openrouter", "opencode", "claude_code"
    model: str
    num_variants: int = 3
    temperature: float = 0.7


class GenerationResponse(BaseModel):
    """Response containing generated variants."""

    request_id: str
    variants: list[ResumeVariant]
    generation_time_ms: int
    tokens_used: int | None = None
    cost_estimate: float | None = None
    created_at: datetime = Field(default_factory=datetime.now)


class IterationRequest(BaseModel):
    """Request to iterate on a selected variant via chat."""

    variant_id: str
    instruction: str  # User's modification request
    llm_provider: str
    model: str


class IterationResponse(BaseModel):
    """Response from iteration."""

    updated_variant: ResumeVariant
    changes_made: list[str]  # Description of changes
    tokens_used: int | None = None
