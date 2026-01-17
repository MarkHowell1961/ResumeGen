from typing import ClassVar

from .base import BaseResumeTemplate
from ..models.resume import Resume


class ATSClassicTemplate(BaseResumeTemplate):
    """ATS-friendly classic resume template.

    Features:
    - Clean, single-column layout
    - Standard section headers for ATS parsing
    - No graphics, tables, or complex formatting
    - Print-optimized with proper margins
    """

    id: ClassVar[str] = "ats_classic"
    name: ClassVar[str] = "ATS Classic"
    description: ClassVar[str] = "Clean, professional template optimized for Applicant Tracking Systems"

    def render_html(self, resume: Resume) -> str:
        """Render the complete resume as HTML."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{resume.contact.name} - Resume</title>
    <style>
{self.get_css()}
    </style>
</head>
<body>
    <div class="resume">
        {self.render_header(resume)}
        {self.render_summary(resume.summary)}
        {self.render_experience(resume)}
        {self.render_education(resume)}
        {self.render_skills(resume)}
        {self.render_projects(resume)}
        {self.render_certifications(resume)}
    </div>
</body>
</html>"""

    def get_css(self) -> str:
        """Get ATS-friendly CSS styles."""
        return """
/* Reset and base styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Times New Roman', Times, Georgia, serif;
    font-size: 11pt;
    line-height: 1.4;
    color: #000000;
    background: #ffffff;
}

.resume {
    max-width: 8.5in;
    margin: 0 auto;
    padding: 0.5in 0.75in;
}

/* Header styles */
.header {
    text-align: center;
    margin-bottom: 16pt;
    border-bottom: 1pt solid #000000;
    padding-bottom: 12pt;
}

.name {
    font-size: 18pt;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 1pt;
    margin-bottom: 6pt;
}

.contact-line {
    font-size: 10pt;
    color: #333333;
    margin-bottom: 4pt;
}

.links {
    font-size: 10pt;
}

.links a {
    color: #0066cc;
    text-decoration: none;
}

.links a:hover {
    text-decoration: underline;
}

/* Section styles */
.section {
    margin-bottom: 14pt;
}

.section-title {
    font-size: 12pt;
    font-weight: bold;
    text-transform: uppercase;
    border-bottom: 1pt solid #000000;
    padding-bottom: 2pt;
    margin-bottom: 8pt;
    letter-spacing: 0.5pt;
}

/* Summary */
.summary {
    text-align: justify;
    font-size: 10.5pt;
}

/* Experience styles */
.experience-item {
    margin-bottom: 12pt;
}

.item-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 2pt;
}

.item-left {
    display: flex;
    align-items: baseline;
    gap: 8pt;
}

.company {
    font-weight: bold;
    font-size: 11pt;
}

.location {
    font-size: 10pt;
    color: #555555;
}

.dates {
    font-size: 10pt;
    color: #333333;
    font-style: italic;
}

.job-title {
    font-style: italic;
    font-size: 10.5pt;
    margin-bottom: 4pt;
}

.description {
    font-size: 10.5pt;
    margin-bottom: 4pt;
}

.achievements {
    list-style-type: disc;
    margin-left: 18pt;
    font-size: 10.5pt;
}

.achievements li {
    margin-bottom: 2pt;
}

/* Education styles */
.education-item {
    margin-bottom: 10pt;
}

.institution {
    font-weight: bold;
    font-size: 11pt;
}

.degree {
    font-style: italic;
    font-size: 10.5pt;
    margin-bottom: 2pt;
}

.details {
    font-size: 10pt;
    color: #333333;
}

/* Skills styles */
.skills-container {
    font-size: 10.5pt;
}

.skill-category {
    margin-bottom: 4pt;
}

.category-name {
    font-weight: bold;
}

.skill-list {
    color: #333333;
}

/* Projects styles */
.project-item {
    margin-bottom: 10pt;
}

.project-header {
    display: flex;
    align-items: baseline;
    gap: 8pt;
    margin-bottom: 2pt;
}

.project-name {
    font-weight: bold;
    font-size: 11pt;
}

.project-link {
    font-size: 9pt;
    color: #0066cc;
    text-decoration: none;
}

.project-description {
    font-size: 10.5pt;
    margin-bottom: 4pt;
}

.technologies {
    font-size: 10pt;
    color: #555555;
    margin-bottom: 4pt;
}

.highlights {
    list-style-type: disc;
    margin-left: 18pt;
    font-size: 10.5pt;
}

.highlights li {
    margin-bottom: 2pt;
}

/* Certifications styles */
.certifications-list {
    list-style-type: disc;
    margin-left: 18pt;
    font-size: 10.5pt;
}

.certifications-list li {
    margin-bottom: 2pt;
}

/* Print styles */
@media print {
    body {
        font-size: 10pt;
    }

    .resume {
        padding: 0;
        max-width: none;
    }

    .links a {
        color: #000000;
    }

    @page {
        margin: 0.5in 0.75in;
        size: letter;
    }
}
"""
