from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """Contact information for the resume header."""

    name: str
    email: str
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    github: str | None = None
    website: str | None = None


class Experience(BaseModel):
    """Work experience entry."""

    company: str
    title: str
    location: str | None = None
    start_date: date
    end_date: date | None = None  # None = current position
    description: str = ""
    achievements: list[str] = Field(default_factory=list)


class Education(BaseModel):
    """Education entry."""

    institution: str
    degree: str
    field: str
    graduation_date: date
    gpa: float | None = None
    honors: str | None = None


class Skill(BaseModel):
    """Skill entry with optional categorization."""

    name: str
    category: str = "technical"  # "technical", "soft", "language", etc.
    proficiency: str | None = None  # "expert", "proficient", "familiar"


class Project(BaseModel):
    """Project entry."""

    name: str
    description: str
    technologies: list[str] = Field(default_factory=list)
    url: str | None = None
    highlights: list[str] = Field(default_factory=list)


class Resume(BaseModel):
    """Complete resume data model."""

    id: str
    name: str  # "Master Resume", "Google SWE v1", etc.
    is_master: bool = False
    contact: ContactInfo
    summary: str | None = None
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    custom_sections: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    source_job_id: str | None = None  # Job this resume was tailored for


class ResumeCreate(BaseModel):
    """Schema for creating a new resume."""

    name: str
    is_master: bool = False
    contact: ContactInfo
    summary: str | None = None
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    source_job_id: str | None = None


class ResumeUpdate(BaseModel):
    """Schema for updating a resume (all fields optional)."""

    name: str | None = None
    is_master: bool | None = None
    contact: ContactInfo | None = None
    summary: str | None = None
    experience: list[Experience] | None = None
    education: list[Education] | None = None
    skills: list[Skill] | None = None
    certifications: list[str] | None = None
    projects: list[Project] | None = None
