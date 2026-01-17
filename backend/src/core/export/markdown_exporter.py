from pathlib import Path
from typing import Optional

from ...models import Resume


class MarkdownExporter:
    """Export resumes to Markdown format."""

    def export(self, resume: Resume) -> str:
        """Export a resume to Markdown.

        Args:
            resume: The resume to export

        Returns:
            Markdown formatted string
        """
        sections = []

        # Header
        sections.append(self._render_header(resume))

        # Summary
        if resume.summary:
            sections.append(self._render_summary(resume.summary))

        # Experience
        if resume.experience:
            sections.append(self._render_experience(resume))

        # Education
        if resume.education:
            sections.append(self._render_education(resume))

        # Skills
        if resume.skills:
            sections.append(self._render_skills(resume))

        # Projects
        if resume.projects:
            sections.append(self._render_projects(resume))

        # Certifications
        if resume.certifications:
            sections.append(self._render_certifications(resume))

        return "\n\n".join(sections)

    def _render_header(self, resume: Resume) -> str:
        """Render the header section."""
        contact = resume.contact
        lines = [f"# {contact.name}", ""]

        # Contact info
        contact_parts = []
        if contact.email:
            contact_parts.append(contact.email)
        if contact.phone:
            contact_parts.append(contact.phone)
        if contact.location:
            contact_parts.append(contact.location)

        if contact_parts:
            lines.append(" | ".join(contact_parts))

        # Links
        links = []
        if contact.linkedin:
            links.append(f"[LinkedIn]({contact.linkedin})")
        if contact.github:
            links.append(f"[GitHub]({contact.github})")
        if contact.website:
            links.append(f"[Portfolio]({contact.website})")

        if links:
            lines.append(" | ".join(links))

        return "\n".join(lines)

    def _render_summary(self, summary: str) -> str:
        """Render the professional summary."""
        return f"## Professional Summary\n\n{summary}"

    def _render_experience(self, resume: Resume) -> str:
        """Render the experience section."""
        lines = ["## Professional Experience", ""]

        for exp in resume.experience:
            # Handle both dict and object access
            if isinstance(exp, dict):
                company = exp.get("company", "")
                title = exp.get("title", "")
                location = exp.get("location", "")
                start_date = exp.get("start_date", "")
                end_date = exp.get("end_date")
                description = exp.get("description", "")
                achievements = exp.get("achievements", [])
            else:
                company = exp.company
                title = exp.title
                location = exp.location
                start_date = exp.start_date
                end_date = exp.end_date
                description = exp.description
                achievements = exp.achievements or []

            # Format dates
            if hasattr(start_date, "strftime"):
                start_str = start_date.strftime("%B %Y")
            else:
                start_str = str(start_date)[:7] if start_date else ""

            if end_date:
                if hasattr(end_date, "strftime"):
                    end_str = end_date.strftime("%B %Y")
                else:
                    end_str = str(end_date)[:7]
            else:
                end_str = "Present"

            # Company header
            location_str = f" - {location}" if location else ""
            lines.append(f"### {company}{location_str}")
            lines.append(f"**{title}** | {start_str} - {end_str}")
            lines.append("")

            if description:
                lines.append(description)
                lines.append("")

            if achievements:
                for achievement in achievements:
                    lines.append(f"- {achievement}")
                lines.append("")

        return "\n".join(lines)

    def _render_education(self, resume: Resume) -> str:
        """Render the education section."""
        lines = ["## Education", ""]

        for edu in resume.education:
            if isinstance(edu, dict):
                institution = edu.get("institution", "")
                degree = edu.get("degree", "")
                field = edu.get("field", "")
                graduation_date = edu.get("graduation_date", "")
                gpa = edu.get("gpa")
                honors = edu.get("honors", "")
            else:
                institution = edu.institution
                degree = edu.degree
                field = edu.field
                graduation_date = edu.graduation_date
                gpa = edu.gpa
                honors = edu.honors

            # Format date
            if hasattr(graduation_date, "strftime"):
                grad_str = graduation_date.strftime("%B %Y")
            else:
                grad_str = str(graduation_date)[:7] if graduation_date else ""

            lines.append(f"### {institution}")
            lines.append(f"**{degree} in {field}** | {grad_str}")

            details = []
            if gpa:
                details.append(f"GPA: {gpa:.2f}")
            if honors:
                details.append(honors)

            if details:
                lines.append(" | ".join(details))

            lines.append("")

        return "\n".join(lines)

    def _render_skills(self, resume: Resume) -> str:
        """Render the skills section."""
        lines = ["## Skills", ""]

        # Group by category
        categories: dict[str, list[str]] = {}
        for skill in resume.skills:
            if isinstance(skill, dict):
                name = skill.get("name", "")
                category = skill.get("category", "Other")
            else:
                name = skill.name
                category = skill.category or "Other"

            category = category.title()
            if category not in categories:
                categories[category] = []
            categories[category].append(name)

        for category, skills in categories.items():
            lines.append(f"**{category}:** {', '.join(skills)}")

        return "\n".join(lines)

    def _render_projects(self, resume: Resume) -> str:
        """Render the projects section."""
        lines = ["## Projects", ""]

        for project in resume.projects:
            if isinstance(project, dict):
                name = project.get("name", "")
                description = project.get("description", "")
                url = project.get("url", "")
                technologies = project.get("technologies", [])
                highlights = project.get("highlights", [])
            else:
                name = project.name
                description = project.description
                url = project.url
                technologies = project.technologies or []
                highlights = project.highlights or []

            # Project header
            if url:
                lines.append(f"### [{name}]({url})")
            else:
                lines.append(f"### {name}")

            if description:
                lines.append(description)
                lines.append("")

            if technologies:
                lines.append(f"**Technologies:** {', '.join(technologies)}")
                lines.append("")

            if highlights:
                for highlight in highlights:
                    lines.append(f"- {highlight}")
                lines.append("")

        return "\n".join(lines)

    def _render_certifications(self, resume: Resume) -> str:
        """Render the certifications section."""
        lines = ["## Certifications", ""]

        for cert in resume.certifications:
            lines.append(f"- {cert}")

        return "\n".join(lines)

    def save(self, resume: Resume, output_path: Path) -> Path:
        """Export and save to a file.

        Args:
            resume: The resume to export
            output_path: Path to save the Markdown file

        Returns:
            The output path
        """
        content = self.export(resume)
        output_path.write_text(content, encoding="utf-8")
        return output_path


def export_resume_to_markdown(resume: Resume) -> str:
    """Convenience function to export a resume to Markdown.

    Args:
        resume: The resume to export

    Returns:
        Markdown formatted string
    """
    exporter = MarkdownExporter()
    return exporter.export(resume)
