"""
Unit tests for resume templates.
"""

from datetime import date
from uuid import uuid4

import pytest

from src.models.resume import (
    ContactInfo,
    Education,
    Experience,
    Project,
    Resume,
    Skill,
)
from src.templates.base import BaseResumeTemplate
from src.templates.ats_classic import ATSClassicTemplate


@pytest.fixture
def sample_contact():
    """Create sample contact info."""
    return ContactInfo(
        name="John Doe",
        email="john@example.com",
        phone="+1-555-123-4567",
        location="San Francisco, CA",
        linkedin="https://linkedin.com/in/johndoe",
        github="https://github.com/johndoe",
        website="https://johndoe.dev",
    )


@pytest.fixture
def sample_experience():
    """Create sample experience entries."""
    return [
        Experience(
            company="Tech Corp",
            title="Senior Software Engineer",
            location="San Francisco, CA",
            start_date=date(2022, 1, 15),
            end_date=None,
            description="Leading backend development",
            achievements=[
                "Increased system performance by 50%",
                "Led team of 5 engineers",
                "Implemented CI/CD pipeline",
            ],
        ),
        Experience(
            company="Startup Inc",
            title="Software Engineer",
            location="Remote",
            start_date=date(2020, 6, 1),
            end_date=date(2021, 12, 31),
            description="Full-stack development",
            achievements=["Built customer portal", "Reduced load times by 30%"],
        ),
    ]


@pytest.fixture
def sample_education():
    """Create sample education entries."""
    return [
        Education(
            institution="MIT",
            degree="Bachelor of Science",
            field="Computer Science",
            graduation_date=date(2020, 5, 15),
            gpa=3.8,
            honors="Magna Cum Laude",
        )
    ]


@pytest.fixture
def sample_skills():
    """Create sample skills."""
    return [
        Skill(name="Python", category="technical", proficiency="expert"),
        Skill(name="JavaScript", category="technical", proficiency="proficient"),
        Skill(name="AWS", category="technical"),
        Skill(name="Leadership", category="soft"),
        Skill(name="Communication", category="soft"),
    ]


@pytest.fixture
def sample_projects():
    """Create sample projects."""
    return [
        Project(
            name="E-commerce Platform",
            description="Full-stack e-commerce solution with React and Node.js",
            technologies=["React", "Node.js", "PostgreSQL"],
            url="https://github.com/johndoe/ecommerce",
            highlights=["10K+ users", "99.9% uptime"],
        )
    ]


@pytest.fixture
def full_resume(sample_contact, sample_experience, sample_education, sample_skills, sample_projects):
    """Create a full resume with all sections."""
    return Resume(
        id=str(uuid4()),
        name="Full Resume",
        is_master=True,
        contact=sample_contact,
        summary="Experienced software engineer with 5+ years building scalable systems.",
        experience=sample_experience,
        education=sample_education,
        skills=sample_skills,
        certifications=["AWS Solutions Architect", "Kubernetes Administrator"],
        projects=sample_projects,
    )


@pytest.fixture
def minimal_resume(sample_contact):
    """Create a minimal resume."""
    return Resume(
        id=str(uuid4()),
        name="Minimal Resume",
        contact=sample_contact,
    )


class TestATSClassicTemplateMetadata:
    """Tests for ATSClassicTemplate metadata."""

    def test_template_id(self):
        """Test template has correct ID."""
        template = ATSClassicTemplate()
        assert template.id == "ats_classic"

    def test_template_name(self):
        """Test template has correct name."""
        template = ATSClassicTemplate()
        assert template.name == "ATS Classic"

    def test_template_description(self):
        """Test template has description."""
        template = ATSClassicTemplate()
        assert "Applicant Tracking Systems" in template.description
        assert len(template.description) > 0

    def test_to_dict(self):
        """Test template to_dict method."""
        template = ATSClassicTemplate()
        data = template.to_dict()
        assert data["id"] == "ats_classic"
        assert data["name"] == "ATS Classic"
        assert "description" in data


class TestATSClassicTemplateRendering:
    """Tests for ATSClassicTemplate rendering."""

    def test_render_html_returns_string(self, full_resume):
        """Test that render_html returns a string."""
        template = ATSClassicTemplate()
        html = template.render_html(full_resume)
        assert isinstance(html, str)

    def test_render_html_contains_doctype(self, full_resume):
        """Test that HTML contains DOCTYPE."""
        template = ATSClassicTemplate()
        html = template.render_html(full_resume)
        assert "<!DOCTYPE html>" in html

    def test_render_html_contains_contact_name(self, full_resume):
        """Test that HTML contains contact name."""
        template = ATSClassicTemplate()
        html = template.render_html(full_resume)
        assert full_resume.contact.name in html

    def test_render_html_contains_title(self, full_resume):
        """Test that HTML title contains name."""
        template = ATSClassicTemplate()
        html = template.render_html(full_resume)
        assert f"<title>{full_resume.contact.name} - Resume</title>" in html

    def test_render_html_contains_css(self, full_resume):
        """Test that HTML contains CSS styles."""
        template = ATSClassicTemplate()
        html = template.render_html(full_resume)
        assert "<style>" in html
        assert "</style>" in html

    def test_minimal_resume_renders(self, minimal_resume):
        """Test that minimal resume renders without errors."""
        template = ATSClassicTemplate()
        html = template.render_html(minimal_resume)
        assert "<!DOCTYPE html>" in html
        assert minimal_resume.contact.name in html


class TestHeaderRendering:
    """Tests for header rendering."""

    def test_render_header_contains_name(self, full_resume):
        """Test header contains name."""
        template = ATSClassicTemplate()
        html = template.render_header(full_resume)
        assert full_resume.contact.name in html

    def test_render_header_contains_email(self, full_resume):
        """Test header contains email."""
        template = ATSClassicTemplate()
        html = template.render_header(full_resume)
        assert full_resume.contact.email in html

    def test_render_header_contains_phone(self, full_resume):
        """Test header contains phone."""
        template = ATSClassicTemplate()
        html = template.render_header(full_resume)
        assert full_resume.contact.phone in html

    def test_render_header_contains_links(self, full_resume):
        """Test header contains social links."""
        template = ATSClassicTemplate()
        html = template.render_header(full_resume)
        assert "LinkedIn" in html
        assert "GitHub" in html
        assert "Portfolio" in html

    def test_render_header_minimal_contact(self):
        """Test header with minimal contact."""
        contact = ContactInfo(name="Jane", email="jane@test.com")
        resume = Resume(id="1", name="Test", contact=contact)
        template = ATSClassicTemplate()
        html = template.render_header(resume)
        assert "Jane" in html
        assert "jane@test.com" in html
        assert "LinkedIn" not in html  # No links provided


class TestSummaryRendering:
    """Tests for summary rendering."""

    def test_render_summary_with_content(self):
        """Test summary renders when provided."""
        template = ATSClassicTemplate()
        html = template.render_summary("Experienced engineer with 10 years.")
        assert "Professional Summary" in html
        assert "Experienced engineer with 10 years." in html

    def test_render_summary_empty(self):
        """Test summary returns empty when None."""
        template = ATSClassicTemplate()
        html = template.render_summary(None)
        assert html == ""

    def test_render_summary_empty_string(self):
        """Test summary returns empty when empty string."""
        template = ATSClassicTemplate()
        html = template.render_summary("")
        assert html == ""


class TestExperienceRendering:
    """Tests for experience rendering."""

    def test_render_experience_contains_companies(self, full_resume):
        """Test experience contains company names."""
        template = ATSClassicTemplate()
        html = template.render_experience(full_resume)
        assert "Tech Corp" in html
        assert "Startup Inc" in html

    def test_render_experience_contains_titles(self, full_resume):
        """Test experience contains job titles."""
        template = ATSClassicTemplate()
        html = template.render_experience(full_resume)
        assert "Senior Software Engineer" in html
        assert "Software Engineer" in html

    def test_render_experience_contains_achievements(self, full_resume):
        """Test experience contains achievements."""
        template = ATSClassicTemplate()
        html = template.render_experience(full_resume)
        assert "Increased system performance by 50%" in html
        assert "Led team of 5 engineers" in html

    def test_render_experience_current_position(self, full_resume):
        """Test current position shows Present."""
        template = ATSClassicTemplate()
        html = template.render_experience(full_resume)
        assert "Present" in html

    def test_render_experience_empty(self, minimal_resume):
        """Test empty experience returns empty."""
        template = ATSClassicTemplate()
        html = template.render_experience(minimal_resume)
        assert html == ""


class TestEducationRendering:
    """Tests for education rendering."""

    def test_render_education_contains_institution(self, full_resume):
        """Test education contains institution."""
        template = ATSClassicTemplate()
        html = template.render_education(full_resume)
        assert "MIT" in html

    def test_render_education_contains_degree(self, full_resume):
        """Test education contains degree."""
        template = ATSClassicTemplate()
        html = template.render_education(full_resume)
        assert "Bachelor of Science" in html
        assert "Computer Science" in html

    def test_render_education_contains_gpa(self, full_resume):
        """Test education contains GPA."""
        template = ATSClassicTemplate()
        html = template.render_education(full_resume)
        assert "GPA: 3.80" in html

    def test_render_education_contains_honors(self, full_resume):
        """Test education contains honors."""
        template = ATSClassicTemplate()
        html = template.render_education(full_resume)
        assert "Magna Cum Laude" in html

    def test_render_education_empty(self, minimal_resume):
        """Test empty education returns empty."""
        template = ATSClassicTemplate()
        html = template.render_education(minimal_resume)
        assert html == ""


class TestSkillsRendering:
    """Tests for skills rendering."""

    def test_render_skills_groups_by_category(self, full_resume):
        """Test skills are grouped by category."""
        template = ATSClassicTemplate()
        html = template.render_skills(full_resume)
        assert "Technical:" in html
        assert "Soft:" in html

    def test_render_skills_contains_skill_names(self, full_resume):
        """Test skills contain skill names."""
        template = ATSClassicTemplate()
        html = template.render_skills(full_resume)
        assert "Python" in html
        assert "JavaScript" in html
        assert "AWS" in html
        assert "Leadership" in html

    def test_render_skills_empty(self, minimal_resume):
        """Test empty skills returns empty."""
        template = ATSClassicTemplate()
        html = template.render_skills(minimal_resume)
        assert html == ""


class TestProjectsRendering:
    """Tests for projects rendering."""

    def test_render_projects_contains_name(self, full_resume):
        """Test projects contain project name."""
        template = ATSClassicTemplate()
        html = template.render_projects(full_resume)
        assert "E-commerce Platform" in html

    def test_render_projects_contains_description(self, full_resume):
        """Test projects contain description."""
        template = ATSClassicTemplate()
        html = template.render_projects(full_resume)
        assert "Full-stack e-commerce solution" in html

    def test_render_projects_contains_technologies(self, full_resume):
        """Test projects contain technologies."""
        template = ATSClassicTemplate()
        html = template.render_projects(full_resume)
        assert "React" in html
        assert "Node.js" in html

    def test_render_projects_contains_url(self, full_resume):
        """Test projects contain URL."""
        template = ATSClassicTemplate()
        html = template.render_projects(full_resume)
        assert "https://github.com/johndoe/ecommerce" in html

    def test_render_projects_contains_highlights(self, full_resume):
        """Test projects contain highlights."""
        template = ATSClassicTemplate()
        html = template.render_projects(full_resume)
        assert "10K+ users" in html
        assert "99.9% uptime" in html

    def test_render_projects_empty(self, minimal_resume):
        """Test empty projects returns empty."""
        template = ATSClassicTemplate()
        html = template.render_projects(minimal_resume)
        assert html == ""


class TestCertificationsRendering:
    """Tests for certifications rendering."""

    def test_render_certifications_contains_certs(self, full_resume):
        """Test certifications renders cert names."""
        template = ATSClassicTemplate()
        html = template.render_certifications(full_resume)
        assert "AWS Solutions Architect" in html
        assert "Kubernetes Administrator" in html

    def test_render_certifications_empty(self, minimal_resume):
        """Test empty certifications returns empty."""
        template = ATSClassicTemplate()
        html = template.render_certifications(minimal_resume)
        assert html == ""


class TestCSS:
    """Tests for CSS generation."""

    def test_get_css_returns_string(self):
        """Test CSS is returned as string."""
        template = ATSClassicTemplate()
        css = template.get_css()
        assert isinstance(css, str)
        assert len(css) > 0

    def test_get_css_contains_body(self):
        """Test CSS contains body styles."""
        template = ATSClassicTemplate()
        css = template.get_css()
        assert "body" in css

    def test_get_css_contains_print_styles(self):
        """Test CSS contains print media query."""
        template = ATSClassicTemplate()
        css = template.get_css()
        assert "@media print" in css

    def test_get_css_contains_section_styles(self):
        """Test CSS contains section styles."""
        template = ATSClassicTemplate()
        css = template.get_css()
        assert ".section" in css
        assert ".section-title" in css
