import json
import time
import uuid
from datetime import datetime
from typing import Any

from ...models import (
    Resume,
    JobDescription,
    ResumeVariant,
    VariantFocus,
    GenerationRequest,
    GenerationResponse,
    IterationRequest,
    IterationResponse,
)
from ...models.llm import LLMProvider
from ...core.llm import get_provider, LLMError, LLMGenerationError
from .prompts import (
    build_system_prompt,
    build_user_prompt,
    build_iteration_prompt,
    FocusConstants,
)


class ResumeGenerationError(Exception):
    """Error during resume generation."""

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class ResumeParseError(Exception):
    """Error parsing LLM response into resume model."""

    def __init__(self, message: str, raw_response: str):
        self.message = message
        self.raw_response = raw_response
        super().__init__(message)


def _parse_resume_from_llm_response(response: str, variant_id: str, focus: str) -> Resume:
    """Parse LLM response into a Resume model."""
    try:
        cleaned_response = response.strip()

        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response[7:]
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response[3:]
        if cleaned_response.endswith("```"):
            cleaned_response = cleaned_response[:-3]

        cleaned_response = cleaned_response.strip()

        data = json.loads(cleaned_response)

        if "contact" in data and isinstance(data["contact"], dict):
            data["contact"] = _ensure_contact_fields(data["contact"])

        if "experience" in data:
            for exp in data["experience"]:
                if isinstance(exp, dict):
                    exp["start_date"] = _parse_date(exp.get("start_date"))
                    # Handle "Present", "Current", null, or empty string as None
                    end_date = exp.get("end_date")
                    if end_date and str(end_date).lower() in ("present", "current", "now", ""):
                        exp["end_date"] = None
                    elif end_date:
                        exp["end_date"] = _parse_date(end_date)

        if "education" in data:
            for edu in data["education"]:
                if isinstance(edu, dict):
                    edu["graduation_date"] = _parse_date(edu.get("graduation_date"))
                    # Ensure 'field' exists - default to degree or "General Studies"
                    if "field" not in edu or not edu["field"]:
                        edu["field"] = edu.get("major", edu.get("degree", "General Studies"))

        # Normalize skills - convert strings to Skill objects
        if "skills" in data:
            normalized_skills = []
            for skill in data["skills"]:
                if isinstance(skill, str):
                    normalized_skills.append({"name": skill, "category": "technical"})
                elif isinstance(skill, dict):
                    if "name" not in skill:
                        continue  # Skip invalid skills
                    normalized_skills.append(skill)
            data["skills"] = normalized_skills

        resume = Resume(**data)

        if not resume.id:
            resume.id = variant_id

        resume.updated_at = datetime.now()

        return resume

    except json.JSONDecodeError as e:
        raise ResumeParseError(
            f"Failed to parse JSON from LLM response: {e}",
            response,
        )
    except (TypeError, ValueError) as e:
        raise ResumeParseError(
            f"Failed to create Resume model: {e}",
            response,
        )
    except Exception as e:
        # Catch pydantic ValidationError and other issues
        raise ResumeParseError(
            f"Resume validation failed: {e}",
            response,
        )


def _ensure_contact_fields(contact: dict) -> dict:
    """Ensure required contact fields have defaults."""
    defaults = {
        "phone": None,
        "location": None,
        "linkedin": None,
        "github": None,
        "website": None,
    }
    for key, default in defaults.items():
        if key not in contact:
            contact[key] = default
    return contact


def _parse_date(date_input) -> str:
    """Parse various date formats to YYYY-MM-DD string."""
    if date_input is None:
        return "2020-01-01"
    if isinstance(date_input, str):
        return date_input
    if hasattr(date_input, "isoformat"):
        return date_input.isoformat()
    return str(date_input)


def _generate_variant_name(job: JobDescription, focus: str) -> str:
    """Generate a descriptive name for a variant."""
    focus_labels: dict[str, str] = {
        VariantFocus.KEYWORD_MATCH.value: "Keyword Optimized",
        VariantFocus.EXPERIENCE_HIGHLIGHT.value: "Experience Focused",
        VariantFocus.ACHIEVEMENT_FOCUS.value: "Achievement Driven",
        VariantFocus.BALANCED.value: "Balanced",
    }
    focus_value = focus.value if isinstance(focus, VariantFocus) else focus
    label = focus_labels.get(focus_value, focus)
    return f"{label} - {job.title} at {job.company}"


def _calculate_highlights(master: Resume, tailored: Resume) -> list[str]:
    """Calculate key changes between master and tailored resume."""
    highlights = []

    if master.summary != tailored.summary:
        highlights.append("Updated professional summary")

    master_skills = {s.name for s in master.skills}
    tailored_skills = {s.name for s in tailored.skills}
    new_skills = tailored_skills - master_skills
    if new_skills:
        highlights.append(f"Added skills: {', '.join(list(new_skills)[:5])}")

    tailored_exp_count = len(tailored.experience)
    if tailored_exp_count != len(master.experience):
        highlights.append(f"Experience entries: {len(master.experience)} → {tailored_exp_count}")

    total_achievements = sum(len(exp.achievements) for exp in tailored.experience)
    master_achievements = sum(len(exp.achievements) for exp in master.experience)
    if total_achievements != master_achievements:
        highlights.append(f"Achievements highlighted: {master_achievements} → {total_achievements}")

    if not highlights:
        highlights = ["Subtle refinements for ATS optimization"]

    return highlights


class ResumeGenerationEngine:
    """Orchestrates resume generation using LLM providers."""

    def __init__(self):
        self._provider_cache: dict[str, str] = {}

    async def generate_variants(
        self,
        master_resume: Resume,
        job: JobDescription,
        llm_provider: str,
        model: str,
        num_variants: int = 3,
        temperature: float = 0.7,
        document_contents: list[dict] | None = None,
    ) -> GenerationResponse:
        """Generate tailored resume variants for a job.

        Args:
            master_resume: The source resume to tailor
            job: The target job description
            llm_provider: LLM provider identifier
            model: Model identifier
            num_variants: Number of variants to generate
            temperature: LLM temperature setting
            document_contents: Optional reference documents

        Returns:
            GenerationResponse with variants
        """
        start_time = time.time()
        total_tokens = 0

        provider_enum = LLMProvider(llm_provider)

        focus_options = [
            VariantFocus.KEYWORD_MATCH,
            VariantFocus.ACHIEVEMENT_FOCUS,
            VariantFocus.BALANCED,
        ]

        if num_variants > len(focus_options):
            num_variants = len(focus_options)

        selected_foci = focus_options[:num_variants]

        provider = get_provider(provider_enum)

        if not await provider.is_available():
            raise ResumeGenerationError(
                f"LLM provider '{llm_provider}' is not available",
                {"provider": llm_provider, "model": model},
            )

        variants: list[ResumeVariant] = []
        errors: list[str] = []

        for focus in selected_foci:
            try:
                variant_id = str(uuid.uuid4())

                focus_value = focus.value if isinstance(focus, VariantFocus) else focus
                system_prompt = build_system_prompt(
                    master_resume, job, focus_value, document_contents
                )
                user_prompt = build_user_prompt(master_resume, job, focus_value, document_contents)

                response = await provider.generate(
                    prompt=user_prompt,
                    model=model,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=8000,
                )

                tailored_resume = _parse_resume_from_llm_response(response, variant_id, focus)

                tailored_resume.name = _generate_variant_name(job, focus)
                tailored_resume.source_job_id = job.id
                tailored_resume.id = variant_id

                highlights = _calculate_highlights(master_resume, tailored_resume)

                match_score = _estimate_match_score(tailored_resume, job)

                variants.append(
                    ResumeVariant(
                        id=variant_id,
                        resume=tailored_resume,
                        focus=focus,
                        match_score=match_score,
                        highlights=highlights,
                    )
                )

            except LLMGenerationError as e:
                errors.append(f"LLM error for {focus}: {e}")
            except ResumeParseError as e:
                errors.append(f"Parse error for {focus}: {e.message}")
            except Exception as e:
                errors.append(f"Unexpected error for {focus}: {str(e)}")

        generation_time_ms = int((time.time() - start_time) * 1000)

        if not variants and errors:
            error_details = "; ".join(errors)
            raise ResumeGenerationError(
                f"All variant generations failed: {error_details}",
                {"errors": errors},
            )

        request_id = str(uuid.uuid4())

        return GenerationResponse(
            request_id=request_id,
            variants=variants,
            generation_time_ms=generation_time_ms,
            tokens_used=total_tokens or None,
            cost_estimate=None,
            created_at=datetime.now(),
        )

    async def iterate_variant(
        self,
        current_resume: Resume,
        instruction: str,
        llm_provider: str,
        model: str,
        temperature: float = 0.7,
    ) -> IterationResponse:
        """Iterate on an existing resume variant.

        Args:
            current_resume: The current resume variant
            instruction: User's modification request
            llm_provider: LLM provider identifier
            model: Model identifier
            temperature: LLM temperature setting

        Returns:
            IterationResponse with updated variant and change descriptions
        """
        provider_enum = LLMProvider(llm_provider)
        provider = get_provider(provider_enum)

        if not await provider.is_available():
            raise ResumeGenerationError(
                f"LLM provider '{llm_provider}' is not available",
                {"provider": llm_provider, "model": model},
            )

        user_prompt = build_iteration_prompt(current_resume, instruction)

        try:
            response = await provider.generate(
                prompt=user_prompt,
                model=model,
                temperature=temperature,
                max_tokens=6000,
            )

            new_resume = _parse_resume_from_llm_response(
                response, current_resume.id, current_resume.name
            )

            new_resume.id = current_resume.id
            new_resume.name = current_resume.name
            new_resume.source_job_id = current_resume.source_job_id

            changes = _describe_changes(current_resume, new_resume)

            return IterationResponse(
                updated_variant=ResumeVariant(
                    id=new_resume.id,
                    resume=new_resume,
                    focus=getattr(current_resume, "focus", VariantFocus.BALANCED),
                    highlights=changes,
                ),
                changes_made=changes,
            )

        except LLMGenerationError as e:
            raise ResumeGenerationError(f"LLM error during iteration: {e}")
        except ResumeParseError as e:
            raise ResumeGenerationError(f"Parse error during iteration: {e.message}")


def _estimate_match_score(resume: Resume, job: JobDescription) -> float:
    """Estimate how well a resume matches a job (0-100)."""
    if not job.skills_required:
        return 50.0

    resume_skills = {s.name.lower() for s in resume.skills}
    job_skills = {s.lower() for s in job.skills_required}

    if not job_skills:
        return 50.0

    matching = resume_skills & job_skills
    score = (len(matching) / len(job_skills)) * 100

    return min(100.0, max(0.0, score))


def _describe_changes(old_resume: Resume, new_resume: Resume) -> list[str]:
    """Describe the changes made between two resume versions."""
    changes = []

    if old_resume.summary != new_resume.summary:
        changes.append("Updated professional summary")

    old_skills = {s.name for s in old_resume.skills}
    new_skills = {s.name for s in new_resume.skills}

    added = new_skills - old_skills
    removed = old_skills - new_skills

    if added:
        changes.append(f"Added skills: {', '.join(list(added)[:3])}")
    if removed:
        changes.append(f"Removed skills: {', '.join(list(removed)[:3])}")

    old_exp_count = len(old_resume.experience)
    new_exp_count = len(new_resume.experience)
    if old_exp_count != new_exp_count:
        changes.append(f"Experience entries: {old_exp_count} → {new_exp_count}")

    old_bullets = sum(len(e.achievements) for e in old_resume.experience)
    new_bullets = sum(len(e.achievements) for e in new_resume.experience)
    if old_bullets != new_bullets:
        changes.append(f"Achievement bullets: {old_bullets} → {new_bullets}")

    if not changes:
        changes = ["Minor refinements"]

    return changes


engine = ResumeGenerationEngine()
