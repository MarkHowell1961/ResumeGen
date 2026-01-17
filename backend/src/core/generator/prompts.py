from ...models.resume import Resume
from ...models.job import JobDescription
from ...models.generation import VariantFocus


class FocusConstants:
    KEYWORD_MATCH = "keyword_match"
    EXPERIENCE_HIGHLIGHT = "experience_highlight"
    ACHIEVEMENT_FOCUS = "achievement_focus"
    BALANCED = "balanced"
    SKILLS_EMPHASIS = "skills_emphasis"


SYSTEM_PROMPT = """You are an expert resume writer specializing in ATS-optimized tech resumes. Your task is to tailor a master resume for a specific job description, following industry best practices.

=== CORE PRINCIPLES ===

1. KEYWORD MATCHING (CRITICAL):
   - Extract ALL required skills from the job description
   - Extract ALL nice-to-have skills from the job description
   - Include these keywords in BOTH the Skills section AND naturally throughout experience bullets
   - Use the EXACT terminology from the job posting (e.g., if they say "React.js", use "React.js" not just "React")
   - Include full versions of abbreviations AND the abbreviation (e.g., "Amazon Web Services (AWS)")

2. ACHIEVEMENT FORMAT:
   - Structure achievements as: "[Action verb] [what you did] resulting in [quantifiable outcome]"
   - Begin EVERY bullet point with a strong action verb
   - Include specific metrics: percentages, dollar amounts, time saved, users impacted
   - Examples of good achievements:
     * "Reduced API latency by 40% through query optimization and Redis caching"
     * "Led migration to microservices architecture, improving deployment frequency by 300%"
     * "Built real-time notification system serving 50K+ daily active users"

3. SKILLS SECTION FORMAT:
   - Structure as: "[Category]: [skill | skill | skill]"
   - Example: "Languages: TypeScript | Python | Go | SQL"
   - Example: "Frameworks: React | Node.js | FastAPI | Django"
   - List skills in order of relevance to the job description

4. PROFESSIONAL SUMMARY:
   - Keep under 50 words
   - Start with your job title/level (e.g., "Senior Software Engineer")
   - Focus on WHY you're a good fit for THIS specific role
   - Use active voice and action words
   - Include years of experience and key expertise areas

5. CONTENT QUALITY:
   - Highlight your BEST achievements only - quality over quantity
   - One page maximum - be concise
   - No fabrication - only use information from the source resume and documents
   - Prioritize recent and relevant experience

Output format: Return a JSON object representing the tailored resume."""


ATS_OPTIMIZATION_GUIDELINES = """
=== ATS OPTIMIZATION RULES ===

FORMATTING:
- Use standard section headings without symbols (Experience, Education, Skills, Projects)
- No tables, columns, text boxes, headers, or footers
- No images, graphics, or special characters in headers
- Simple bullet points only (-)
- All text must be easily parseable

KEYWORD STRATEGY:
- Mirror the job description's exact language
- Include skills mentioned in job requirements within experience bullets
- Place most important/matching skills first in lists
- Include both technical terms and business outcomes

SECTION ORDER:
1. Professional Summary (headline style)
2. Contact Information
3. Skills (categorized)
4. Work Experience (reverse chronological)
5. Education
6. Projects (with GitHub links if available)
7. Certifications (if relevant)

EXPERIENCE FORMAT:
- Company, Location | Title | MM/YYYY - MM/YYYY (or "Present")
- 3-5 bullet points per role, each starting with action verb
- Most recent/relevant positions get more detail
"""


def format_resume_for_prompt(resume: Resume) -> str:
    """Format a resume as a detailed string for inclusion in a prompt."""
    lines = []

    lines.append("=== MASTER RESUME ===")
    lines.append(f"Name: {resume.contact.name}")
    lines.append(f"Email: {resume.contact.email}")
    if resume.contact.phone:
        lines.append(f"Phone: {resume.contact.phone}")
    if resume.contact.location:
        lines.append(f"Location: {resume.contact.location}")
    if resume.contact.linkedin:
        lines.append(f"LinkedIn: {resume.contact.linkedin}")
    if resume.contact.github:
        lines.append(f"GitHub: {resume.contact.github}")

    if resume.summary:
        lines.append(f"\nSummary: {resume.summary}")

    if resume.experience:
        lines.append("\n--- EXPERIENCE ---")
        for exp in resume.experience:
            lines.append(f"\n{exp.title} at {exp.company}")
            lines.append(f"  Duration: {exp.start_date} to {exp.end_date or 'Present'}")
            if exp.location:
                lines.append(f"  Location: {exp.location}")
            if exp.description:
                lines.append(f"  Description: {exp.description}")
            if exp.achievements:
                lines.append("  Achievements:")
                for ach in exp.achievements:
                    lines.append(f"    - {ach}")

    if resume.education:
        lines.append("\n--- EDUCATION ---")
        for edu in resume.education:
            lines.append(f"\n{edu.degree} in {edu.field}")
            lines.append(f"  Institution: {edu.institution}")
            lines.append(f"  Graduation: {edu.graduation_date}")
            if edu.gpa:
                lines.append(f"  GPA: {edu.gpa}")

    if resume.skills:
        lines.append("\n--- SKILLS ---")
        by_category: dict[str, list[str]] = {}
        for skill in resume.skills:
            category = skill.category or "other"
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(skill.name)
        for category, skills in by_category.items():
            lines.append(f"  {category}: {', '.join(skills)}")

    if resume.projects:
        lines.append("\n--- PROJECTS ---")
        for proj in resume.projects:
            lines.append(f"\n{proj.name}")
            lines.append(f"  Description: {proj.description}")
            if proj.technologies:
                lines.append(f"  Technologies: {', '.join(proj.technologies)}")

    if resume.certifications:
        lines.append("\n--- CERTIFICATIONS ---")
        for cert in resume.certifications:
            lines.append(f"  - {cert}")

    return "\n".join(lines)


def format_job_for_prompt(job: JobDescription) -> str:
    """Format a job description as a detailed string for inclusion in a prompt."""
    lines = []

    lines.append("=== TARGET JOB ===")
    lines.append(f"Title: {job.title}")
    lines.append(f"Company: {job.company}")
    if job.location:
        lines.append(f"Location: {job.location}")
    if job.remote:
        lines.append(f"Remote policy: {job.remote}")

    lines.append(f"\nJob Description:\n{job.description}")

    if job.responsibilities:
        lines.append("\nKey Responsibilities:")
        for resp in job.responsibilities:
            lines.append(f"  - {resp}")

    if job.requirements:
        lines.append("\nRequirements:")
        for req in job.requirements:
            lines.append(f"  - {req}")

    if job.nice_to_have:
        lines.append("\nNice to Have:")
        for nice in job.nice_to_have:
            lines.append(f"  - {nice}")

    if job.skills_required:
        lines.append(f"\nRequired Skills: {', '.join(job.skills_required)}")

    if job.keywords:
        lines.append(f"\nExtracted Keywords: {', '.join(job.keywords)}")

    return "\n".join(lines)


def format_documents_for_prompt(documents: list[dict]) -> str:
    """Format reference documents for inclusion in a prompt."""
    if not documents:
        return ""

    lines = ["\n=== REFERENCE DOCUMENTS ==="]
    for i, doc in enumerate(documents, 1):
        lines.append(f"\n--- Document {i}: {doc.get('name', 'Untitled')} ---")
        content = doc.get("content", "")
        if len(content) > 2000:
            content = content[:2000] + "... [truncated]"
        lines.append(content)

    return "\n".join(lines)


def build_system_prompt(
    resume: Resume,
    job: JobDescription,
    focus: str,
    documents: list[dict] | None = None,
) -> str:
    """Build the system prompt for resume tailoring."""
    prompt_parts = [
        SYSTEM_PROMPT,
        "",
        ATS_OPTIMIZATION_GUIDELINES,
    ]

    if focus == VariantFocus.KEYWORD_MATCH:
        prompt_parts.extend(
            [
                "",
                "=== FOCUS: MAXIMUM KEYWORD MATCH ===",
                "This variant should MAXIMIZE alignment with the job description.",
                "",
                "CRITICAL REQUIREMENTS:",
                "  1. Extract EVERY skill mentioned in the job requirements",
                "  2. Extract EVERY skill from nice-to-have section",
                "  3. Include ALL extracted skills in your Skills section",
                "  4. Weave these keywords naturally into experience bullet points",
                "  5. Use EXACT terminology from the job posting",
                "  6. If job says 'React.js' use 'React.js', if it says 'AWS' also include 'Amazon Web Services (AWS)'",
                "",
                "SKILL MATCHING STRATEGY:",
                "  - Required skills: MUST appear in Skills section AND in at least one experience bullet",
                "  - Nice-to-have skills: Include in Skills section, reference in experience if truthful",
                "  - Reorder skills to put job-matching skills FIRST in each category",
                "  - Add skills from job description that candidate has but didn't list",
            ]
        )
    elif focus == VariantFocus.EXPERIENCE_HIGHLIGHT:
        prompt_parts.extend(
            [
                "",
                "=== FOCUS: EXPERIENCE HIGHLIGHTING ===",
                "This variant should EMPHASIZE relevant work experience while matching job requirements.",
                "",
                "CRITICAL REQUIREMENTS:",
                "  1. Identify which job responsibilities match candidate's experience",
                "  2. Expand those experiences with detailed, quantified achievements",
                "  3. Still include all relevant keywords from job description",
                "",
                "EXPERIENCE STRATEGY:",
                "  - Lead each role with the most job-relevant achievements",
                "  - Use format: '[Action verb] [what you did] resulting in [quantifiable outcome]'",
                "  - Include metrics: percentages, dollar amounts, user counts, time saved",
                "  - Show progression and increasing responsibility",
                "  - Map each job requirement to a specific experience bullet",
            ]
        )
    elif focus == VariantFocus.ACHIEVEMENT_FOCUS:
        prompt_parts.extend(
            [
                "",
                "=== FOCUS: QUANTIFIED ACHIEVEMENTS ===",
                "This variant should LEAD with measurable impact while matching job requirements.",
                "",
                "CRITICAL REQUIREMENTS:",
                "  1. EVERY bullet point must have a quantified outcome",
                "  2. Still include all relevant keywords from job description",
                "",
                "ACHIEVEMENT STRUCTURE (use this format):",
                "  '[Strong action verb] [specific task/project] resulting in [NUMBER/METRIC]'",
                "",
                "EXAMPLES OF GOOD ACHIEVEMENTS:",
                "  - 'Reduced deployment time by 75% by implementing CI/CD pipeline with Jenkins'",
                "  - 'Scaled microservices architecture to handle 10M daily requests'",
                "  - 'Led team of 5 engineers to deliver $2M revenue feature ahead of schedule'",
                "  - 'Decreased customer churn by 15% through improved UX and faster load times'",
                "",
                "ACTION VERBS TO USE: Led, Built, Designed, Implemented, Reduced, Increased,",
                "  Automated, Optimized, Scaled, Architected, Migrated, Improved, Delivered",
            ]
        )
    else:  # BALANCED
        prompt_parts.extend(
            [
                "",
                "=== FOCUS: BALANCED OPTIMIZATION ===",
                "This variant BALANCES keyword matching with achievement focus for best overall fit.",
                "",
                "CRITICAL REQUIREMENTS:",
                "  1. Include all required skills from job description",
                "  2. Quantify achievements where possible",
                "  3. Create a compelling narrative that fits the role",
                "",
                "BALANCED STRATEGY:",
                "  - Skills section: Include all job-relevant skills, ordered by relevance",
                "  - Experience: Lead with most relevant achievements, include keywords naturally",
                "  - Summary: Tailored to this specific role, under 50 words",
                "  - Overall: Readable, professional, optimized for both ATS and human reviewers",
            ]
        )

    return "\n".join(prompt_parts)


def build_user_prompt(
    resume: Resume,
    job: JobDescription,
    focus: str,
    documents: list[dict] | None = None,
) -> str:
    """Build the user prompt for resume tailoring."""
    prompt_parts = [
        "Please tailor the master resume for the target job.",
        "",
        format_resume_for_prompt(resume),
        "",
        format_job_for_prompt(job),
    ]

    if documents:
        prompt_parts.append(format_documents_for_prompt(documents))

    prompt_parts.extend(
        [
            "",
            "=== TASK ===",
            f"Create a tailored resume variant with focus: {focus}.",
            "",
            "STEP 1 - ANALYZE THE JOB:",
            "Before writing, identify from the job description:",
            "  - Required technical skills (MUST include all of these)",
            "  - Nice-to-have skills (include as many as truthfully possible)",
            "  - Key responsibilities (match these to experience)",
            "  - Industry keywords and terminology (use exact phrasing)",
            "",
            "STEP 2 - TAILOR THE RESUME:",
            "1. CONTACT: Keep EXACTLY the same as master resume",
            "2. SUMMARY: Rewrite in under 50 words, starting with job title,",
            "   explaining why candidate is perfect for THIS specific role",
            "3. SKILLS: ",
            "   - Include ALL required skills from job description",
            "   - Format as categories: 'Languages: Python | TypeScript | Go'",
            "   - Order by relevance to job (most relevant first)",
            "   - Each skill should be an object: {\"name\": \"Python\", \"category\": \"languages\"}",
            "4. EXPERIENCE:",
            "   - Keep company, title, dates, location unchanged",
            "   - Rewrite achievements to incorporate job keywords",
            "   - Format: '[Action verb] [task] resulting in [quantified outcome]'",
            "   - Lead with achievements most relevant to job requirements",
            "   - 3-5 bullets per role maximum",
            "5. EDUCATION: Keep as-is, include GPA only if 3.5+",
            "6. PROJECTS: Include 2+ relevant projects with technologies used",
            "",
            "STEP 3 - OUTPUT FORMAT:",
            "Return ONLY a valid JSON object (no markdown, no explanation):",
            """{
  "id": "will-be-auto-generated",
  "name": "Variant name",
  "is_master": false,
  "contact": {"name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "...", "github": "..."},
  "summary": "Under 50 words, tailored to this job",
  "experience": [
    {
      "company": "...",
      "title": "...",
      "location": "...",
      "start_date": "YYYY-MM-DD",
      "end_date": "YYYY-MM-DD or null for current",
      "description": "Brief role description",
      "achievements": ["Achievement with metrics...", "..."]
    }
  ],
  "education": [{"institution": "...", "degree": "...", "field": "...", "graduation_date": "YYYY-MM-DD", "gpa": null}],
  "skills": [{"name": "Python", "category": "languages"}, {"name": "React", "category": "frameworks"}],
  "certifications": ["Cert name"],
  "projects": [{"name": "...", "description": "...", "technologies": ["..."], "url": "...", "highlights": ["..."]}]
}""",
            "",
            "CRITICAL: Return ONLY the JSON. No ```json, no explanation, no preamble.",
        ]
    )

    return "\n".join(prompt_parts)


def build_iteration_prompt(
    current_resume: Resume,
    instruction: str,
) -> str:
    """Build a prompt for iterating on an existing resume variant."""
    lines = [
        "You have an existing tailored resume. Apply the user's requested changes.",
        "",
        "=== CURRENT RESUME ===",
        format_resume_for_prompt(current_resume),
        "",
        f"=== USER INSTRUCTION ===",
        instruction,
        "",
        "=== TASK ===",
        "Apply the requested changes to the resume while maintaining:",
        "  - Professional formatting and ATS compatibility",
        "  - No fabrication of information",
        "  - Consistency with the rest of the resume",
        "",
        "Return the modified resume as a JSON object with the same structure.",
        "Return ONLY the JSON object, no markdown code blocks, no explanations.",
    ]

    return "\n".join(lines)
