from abc import ABC, abstractmethod
from typing import ClassVar

from ..models.resume import Resume


class BaseResumeTemplate(ABC):
    """Abstract base class for code-based resume templates."""

    # Template metadata
    id: ClassVar[str]
    name: ClassVar[str]
    description: ClassVar[str]

    @abstractmethod
    def render_html(self, resume: Resume) -> str:
        """Render the resume to HTML.

        Args:
            resume: The resume data to render

        Returns:
            Complete HTML document as a string
        """
        pass

    @abstractmethod
    def get_css(self) -> str:
        """Get the CSS styles for this template.

        Returns:
            CSS stylesheet as a string
        """
        pass

    def render_header(self, resume: Resume) -> str:
        """Render the header section with contact info.

        Can be overridden by subclasses for custom header styling.
        """
        contact = resume.contact
        contact_parts = [contact.email]

        if contact.phone:
            contact_parts.append(contact.phone)
        if contact.location:
            contact_parts.append(contact.location)

        links = []
        if contact.linkedin:
            links.append(f'<a href="{contact.linkedin}">LinkedIn</a>')
        if contact.github:
            links.append(f'<a href="{contact.github}">GitHub</a>')
        if contact.website:
            links.append(f'<a href="{contact.website}">Portfolio</a>')

        links_html = f'<div class="links">{" | ".join(links)}</div>' if links else ""

        return f"""
        <header class="header">
            <h1 class="name">{contact.name}</h1>
            <div class="contact-line">{" | ".join(contact_parts)}</div>
            {links_html}
        </header>
        """

    def render_summary(self, summary: str | None) -> str:
        """Render the professional summary section."""
        if not summary:
            return ""

        return f"""
        <section class="section">
            <h2 class="section-title">Professional Summary</h2>
            <p class="summary">{summary}</p>
        </section>
        """

    def render_experience(self, resume: Resume) -> str:
        """Render the work experience section."""
        if not resume.experience:
            return ""

        items_html = ""
        for exp in resume.experience:
            end_date = exp.end_date.strftime("%B %Y") if exp.end_date else "Present"
            start_date = exp.start_date.strftime("%B %Y")

            achievements_html = ""
            if exp.achievements:
                items = "".join(f"<li>{achievement}</li>" for achievement in exp.achievements)
                achievements_html = f'<ul class="achievements">{items}</ul>'

            location_html = f'<span class="location">{exp.location}</span>' if exp.location else ""

            items_html += f"""
            <div class="experience-item">
                <div class="item-header">
                    <div class="item-left">
                        <span class="company">{exp.company}</span>
                        {location_html}
                    </div>
                    <span class="dates">{start_date} - {end_date}</span>
                </div>
                <div class="job-title">{exp.title}</div>
                {f'<p class="description">{exp.description}</p>' if exp.description else ''}
                {achievements_html}
            </div>
            """

        return f"""
        <section class="section">
            <h2 class="section-title">Professional Experience</h2>
            {items_html}
        </section>
        """

    def render_education(self, resume: Resume) -> str:
        """Render the education section."""
        if not resume.education:
            return ""

        items_html = ""
        for edu in resume.education:
            grad_date = edu.graduation_date.strftime("%B %Y")

            details = []
            if edu.gpa:
                details.append(f"GPA: {edu.gpa:.2f}")
            if edu.honors:
                details.append(edu.honors)

            details_html = f'<span class="details">{" | ".join(details)}</span>' if details else ""

            items_html += f"""
            <div class="education-item">
                <div class="item-header">
                    <span class="institution">{edu.institution}</span>
                    <span class="dates">{grad_date}</span>
                </div>
                <div class="degree">{edu.degree} in {edu.field}</div>
                {details_html}
            </div>
            """

        return f"""
        <section class="section">
            <h2 class="section-title">Education</h2>
            {items_html}
        </section>
        """

    def render_skills(self, resume: Resume) -> str:
        """Render the skills section."""
        if not resume.skills:
            return ""

        # Group skills by category
        categories: dict[str, list[str]] = {}
        for skill in resume.skills:
            category = skill.category.title()
            if category not in categories:
                categories[category] = []
            categories[category].append(skill.name)

        items_html = ""
        for category, skills in categories.items():
            items_html += f"""
            <div class="skill-category">
                <span class="category-name">{category}:</span>
                <span class="skill-list">{", ".join(skills)}</span>
            </div>
            """

        return f"""
        <section class="section">
            <h2 class="section-title">Skills</h2>
            <div class="skills-container">
                {items_html}
            </div>
        </section>
        """

    def render_certifications(self, resume: Resume) -> str:
        """Render the certifications section."""
        if not resume.certifications:
            return ""

        items = "".join(f"<li>{cert}</li>" for cert in resume.certifications)

        return f"""
        <section class="section">
            <h2 class="section-title">Certifications</h2>
            <ul class="certifications-list">
                {items}
            </ul>
        </section>
        """

    def render_projects(self, resume: Resume) -> str:
        """Render the projects section."""
        if not resume.projects:
            return ""

        items_html = ""
        for project in resume.projects:
            tech_html = ""
            if project.technologies:
                tech_html = f'<div class="technologies">Technologies: {", ".join(project.technologies)}</div>'

            highlights_html = ""
            if project.highlights:
                items = "".join(f"<li>{h}</li>" for h in project.highlights)
                highlights_html = f'<ul class="highlights">{items}</ul>'

            url_html = ""
            if project.url:
                url_html = f'<a href="{project.url}" class="project-link">{project.url}</a>'

            items_html += f"""
            <div class="project-item">
                <div class="project-header">
                    <span class="project-name">{project.name}</span>
                    {url_html}
                </div>
                <p class="project-description">{project.description}</p>
                {tech_html}
                {highlights_html}
            </div>
            """

        return f"""
        <section class="section">
            <h2 class="section-title">Projects</h2>
            {items_html}
        </section>
        """

    def to_dict(self) -> dict:
        """Convert template metadata to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
        }
