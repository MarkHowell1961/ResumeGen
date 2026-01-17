"""
Unit tests for Pydantic models.
"""

from datetime import date, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.models.resume import (
    ContactInfo,
    Education,
    Experience,
    Project,
    Resume,
    ResumeCreate,
    ResumeUpdate,
    Skill,
)
from src.models.job import (
    JobDescription,
    JobParseRequest,
    JobParseResponse,
    JobManualInput,
    LLMJobParseRequest,
    LLMJobParseResponse,
)


class TestContactInfo:
    """Tests for ContactInfo model."""

    def test_minimal_contact(self):
        """Test creating contact with only required fields."""
        contact = ContactInfo(name="John Doe", email="john@example.com")
        assert contact.name == "John Doe"
        assert contact.email == "john@example.com"
        assert contact.phone is None
        assert contact.location is None

    def test_full_contact(self):
        """Test creating contact with all fields."""
        contact = ContactInfo(
            name="John Doe",
            email="john@example.com",
            phone="+1-555-123-4567",
            location="San Francisco, CA",
            linkedin="https://linkedin.com/in/johndoe",
            github="https://github.com/johndoe",
            website="https://johndoe.dev",
        )
        assert contact.name == "John Doe"
        assert contact.phone == "+1-555-123-4567"
        assert contact.linkedin == "https://linkedin.com/in/johndoe"

    def test_missing_required_field(self):
        """Test that missing required fields raise ValidationError."""
        with pytest.raises(ValidationError):
            ContactInfo(name="John Doe")  # Missing email


class TestExperience:
    """Tests for Experience model."""

    def test_current_position(self):
        """Test experience with no end date (current position)."""
        exp = Experience(
            company="Tech Corp",
            title="Software Engineer",
            start_date=date(2022, 1, 15),
            end_date=None,
        )
        assert exp.company == "Tech Corp"
        assert exp.end_date is None
        assert exp.achievements == []

    def test_past_position_with_achievements(self):
        """Test past position with achievements."""
        exp = Experience(
            company="Startup Inc",
            title="Junior Developer",
            location="Remote",
            start_date=date(2020, 6, 1),
            end_date=date(2021, 12, 31),
            description="Built web applications",
            achievements=["Increased performance by 50%", "Led team of 3"],
        )
        assert exp.title == "Junior Developer"
        assert len(exp.achievements) == 2
        assert exp.location == "Remote"


class TestEducation:
    """Tests for Education model."""

    def test_education_with_gpa(self):
        """Test education entry with GPA."""
        edu = Education(
            institution="MIT",
            degree="Bachelor of Science",
            field="Computer Science",
            graduation_date=date(2020, 5, 15),
            gpa=3.8,
            honors="Magna Cum Laude",
        )
        assert edu.institution == "MIT"
        assert edu.gpa == 3.8
        assert edu.honors == "Magna Cum Laude"

    def test_education_minimal(self):
        """Test education with minimal fields."""
        edu = Education(
            institution="Stanford University",
            degree="Master of Science",
            field="AI",
            graduation_date=date(2022, 6, 1),
        )
        assert edu.gpa is None
        assert edu.honors is None


class TestSkill:
    """Tests for Skill model."""

    def test_skill_defaults(self):
        """Test skill with default category."""
        skill = Skill(name="Python")
        assert skill.name == "Python"
        assert skill.category == "technical"
        assert skill.proficiency is None

    def test_skill_full(self):
        """Test skill with all fields."""
        skill = Skill(name="Leadership", category="soft", proficiency="expert")
        assert skill.category == "soft"
        assert skill.proficiency == "expert"


class TestProject:
    """Tests for Project model."""

    def test_project_minimal(self):
        """Test project with minimal fields."""
        project = Project(name="Portfolio", description="Personal website")
        assert project.name == "Portfolio"
        assert project.technologies == []
        assert project.highlights == []

    def test_project_full(self):
        """Test project with all fields."""
        project = Project(
            name="E-commerce Platform",
            description="Full-stack e-commerce solution",
            technologies=["React", "Node.js", "PostgreSQL"],
            url="https://github.com/user/ecommerce",
            highlights=["10K+ users", "99.9% uptime"],
        )
        assert len(project.technologies) == 3
        assert len(project.highlights) == 2


class TestResume:
    """Tests for Resume model."""

    def test_resume_minimal(self):
        """Test resume with minimal fields."""
        resume = Resume(
            id=str(uuid4()),
            name="My Resume",
            contact=ContactInfo(name="John", email="john@test.com"),
        )
        assert resume.is_master is False
        assert resume.experience == []
        assert resume.skills == []

    def test_master_resume(self):
        """Test master resume flag."""
        resume = Resume(
            id=str(uuid4()),
            name="Master Resume",
            is_master=True,
            contact=ContactInfo(name="John", email="john@test.com"),
            summary="Experienced software engineer",
        )
        assert resume.is_master is True
        assert resume.summary == "Experienced software engineer"

    def test_resume_with_experience(self):
        """Test resume with experience entries."""
        resume = Resume(
            id=str(uuid4()),
            name="Full Resume",
            contact=ContactInfo(name="John", email="john@test.com"),
            experience=[
                Experience(
                    company="Company A",
                    title="Senior Dev",
                    start_date=date(2022, 1, 1),
                ),
                Experience(
                    company="Company B",
                    title="Junior Dev",
                    start_date=date(2020, 1, 1),
                    end_date=date(2021, 12, 31),
                ),
            ],
        )
        assert len(resume.experience) == 2

    def test_resume_timestamps(self):
        """Test that timestamps are auto-populated."""
        resume = Resume(
            id=str(uuid4()),
            name="Test Resume",
            contact=ContactInfo(name="John", email="john@test.com"),
        )
        assert isinstance(resume.created_at, datetime)
        assert isinstance(resume.updated_at, datetime)


class TestResumeCreate:
    """Tests for ResumeCreate schema."""

    def test_create_schema(self):
        """Test create schema without id."""
        create = ResumeCreate(
            name="New Resume",
            contact=ContactInfo(name="John", email="john@test.com"),
        )
        assert create.name == "New Resume"
        assert not hasattr(create, "id") or getattr(create, "id", None) is None


class TestResumeUpdate:
    """Tests for ResumeUpdate schema."""

    def test_partial_update(self):
        """Test that all fields are optional."""
        update = ResumeUpdate(name="Updated Name")
        assert update.name == "Updated Name"
        assert update.contact is None
        assert update.experience is None

    def test_empty_update(self):
        """Test empty update."""
        update = ResumeUpdate()
        assert update.name is None


class TestJobDescription:
    """Tests for JobDescription model."""

    def test_job_minimal(self):
        """Test job with minimal fields."""
        job = JobDescription(
            id=str(uuid4()),
            url="https://jobs.example.com/123",
            title="Software Engineer",
            company="Tech Inc",
            description="Building great software",
        )
        assert job.title == "Software Engineer"
        assert job.requirements == []
        assert job.skills_required == []

    def test_job_full(self):
        """Test job with all fields."""
        job = JobDescription(
            id=str(uuid4()),
            url="https://jobs.example.com/456",
            title="Senior Backend Engineer",
            company="Startup Co",
            location="San Francisco, CA",
            salary_range="$150K - $200K",
            job_type="full-time",
            remote="hybrid",
            description="Lead backend development",
            requirements=["5+ years Python", "AWS experience"],
            nice_to_have=["Kubernetes", "Go"],
            responsibilities=["Design systems", "Mentor juniors"],
            keywords=["backend", "python", "leadership"],
            skills_required=["Python", "AWS", "PostgreSQL"],
        )
        assert len(job.requirements) == 2
        assert len(job.skills_required) == 3
        assert job.remote == "hybrid"


class TestJobParseRequest:
    """Tests for JobParseRequest model."""

    def test_parse_request_defaults(self):
        """Test parse request with defaults."""
        req = JobParseRequest(url="https://jobs.example.com/123")
        assert req.use_llm_fallback is True
        assert req.force_llm is False

    def test_parse_request_force_llm(self):
        """Test parse request forcing LLM."""
        req = JobParseRequest(
            url="https://jobs.example.com/123",
            force_llm=True,
        )
        assert req.force_llm is True


class TestJobParseResponse:
    """Tests for JobParseResponse model."""

    def test_parse_response(self):
        """Test parse response structure."""
        job = JobDescription(
            id="123",
            url="https://test.com",
            title="Engineer",
            company="Corp",
            description="Job desc",
        )
        resp = JobParseResponse(job=job, confidence=0.85, warnings=["Low confidence"])
        assert resp.confidence == 0.85
        assert len(resp.warnings) == 1


class TestLLMJobParseRequest:
    """Tests for LLMJobParseRequest model."""

    def test_llm_request_defaults(self):
        """Test LLM parse request defaults."""
        req = LLMJobParseRequest(url="https://jobs.example.com/123")
        assert req.provider == "opencode"
        assert req.model == "auto"

    def test_llm_request_openrouter(self):
        """Test LLM parse request with OpenRouter."""
        req = LLMJobParseRequest(
            url="https://jobs.example.com/123",
            provider="openrouter",
            model="gpt-4o",
        )
        assert req.provider == "openrouter"
        assert req.model == "gpt-4o"


class TestLLMJobParseResponse:
    """Tests for LLMJobParseResponse model."""

    def test_llm_response(self):
        """Test LLM parse response."""
        job = JobDescription(
            id="123",
            url="https://test.com",
            title="Engineer",
            company="Corp",
            description="Job desc",
        )
        resp = LLMJobParseResponse(
            job=job,
            confidence=0.92,
            extraction_method="llm-url-analysis",
            ai_notes="Successfully extracted all fields",
        )
        assert resp.extraction_method == "llm-url-analysis"
        assert resp.ai_notes == "Successfully extracted all fields"


class TestJobManualInput:
    """Tests for JobManualInput model."""

    def test_manual_input(self):
        """Test manual job input."""
        manual = JobManualInput(
            title="Developer",
            company="Startup",
            description="Build software",
            requirements=["Python", "React"],
        )
        assert manual.title == "Developer"
        assert len(manual.requirements) == 2
        assert manual.url is None
