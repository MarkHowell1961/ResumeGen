import json
import logging
import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from ...models.job import JobDescription

logger = logging.getLogger(__name__)

JOB_ANALYSIS_PROMPT = """You are a job posting analyst. Your ONLY task is to extract job-relevant information from the provided URL.

## CRITICAL - WHAT TO IGNORE:
- Navigation menus, footers, company branding
- "About Us" pages, company blogs, press releases
- Cookie banners, privacy policy links
- Unrelated content, ads, sidebar content

## CRITICAL - WHAT TO EXTRACT:
1. Job title (exact wording from posting)
2. Company name
3. Location (city, state, or "Remote"/"Hybrid")
4. Job type: full-time | part-time | contract | internship
5. Remote policy: remote | hybrid | on-site
6. Salary range (exact text if mentioned, e.g. "$120K-$180K")
7. Comprehensive 2-3 paragraph description
8. Core responsibilities (bullet points)
9. Requirements - must-have qualifications
10. Nice-to-have - preferred qualifications
11. Required skills/technologies (technical and soft skills)
12. Benefits (structured):
    - health_insurance: {"type": "string", "coverage": "string", "details": "string"}
    - retirement: {"type": "string", "details": "string"}
    - time_off: {"type": "string", "details": "string"}
    - other: ["benefit1", "benefit2"]
13. Confidence score (0.0-1.0)
14. Extraction notes

## OUTPUT FORMAT:
Return ONLY valid JSON, no markdown formatting:
{{
    "title": "exact job title",
    "company": "company name",
    "location": "location or 'Remote'",
    "job_type": "full-time | part-time | contract | internship",
    "remote": "remote | hybrid | on-site",
    "salary_range": "exact salary text or null",
    "description": "comprehensive summary (2-3 paragraphs)",
    "responsibilities": ["responsibility 1", ...],
    "requirements": ["requirement 1", ...],
    "nice_to_have": ["nice to have 1", ...],
    "skills_required": ["skill 1", "skill 2", ...],
    "benefits": {{
        "health_insurance": {{"type": "medical/dental/vision", "coverage": "employee-only/family", "details": "..."}},
        "retirement": {{"type": "401k/other", "details": "matching % or details"}},
        "time_off": {{"type": "PTO/unlimited", "details": "days or policy"}},
        "other": ["other benefit 1", "other benefit 2"]
    }},
    "confidence": 0.95,
    "notes": "extraction notes or 'All fields extracted successfully'"
}}

If information is not explicitly stated in the posting, set field to null/empty.
"""


@dataclass
class LLMJobResult:
    """Result from LLM URL analysis."""

    job: JobDescription
    confidence: float
    notes: Optional[str] = None
    extraction_method: str = "llm-url-analysis"


class LLMUrlAnalyzer:
    """Analyzes job URLs using LLM with URL browsing capability.

    Provider priority:
    1. OpenCode Zen (uses minimax-m2.1-free - FREE during beta)
    2. OpenRouter (GPT-4o)
    3. OpenCode CLI
    """

    def __init__(self, llm_provider=None):
        """Initialize the analyzer.

        Args:
            llm_provider: An LLM provider instance with a generate method.
                         If None, uses OpenCode Zen API as primary.
        """
        self.llm_provider = llm_provider
        self.prompt_template = JOB_ANALYSIS_PROMPT

    async def analyze_url(self, url: str, provider: str = "opencode-zen") -> LLMJobResult:
        """Send URL to LLM for analysis.

        Args:
            url: The job posting URL to analyze
            provider: LLM provider to use ("opencode-zen", "openrouter", "opencode")

        Returns:
            LLMJobResult with extracted job data
        """
        logger.info(f"Analyzing job URL with {provider}: {url}")

        if provider == "opencode-zen":
            return await self._analyze_with_opencode_zen(url)
        elif provider == "openrouter":
            return await self._analyze_with_openrouter(url)
        elif provider == "opencode":
            return await self._analyze_with_opencode_cli(url)
        else:
            return await self._analyze_with_opencode_zen(url)

    async def _analyze_with_opencode_zen(self, url: str) -> LLMJobResult:
        """Use OpenCode Zen API with MiniMax M2.1 (free)."""
        try:
            from ...core.llm.opencode_zen import OpenCodeZenProvider

            zen = OpenCodeZenProvider()
            is_available = await zen.is_available()
            if not is_available:
                logger.warning("OpenCode Zen not available, trying OpenRouter")
                return await self._analyze_with_openrouter(url)

            prompt = self.prompt_template.format(url=url)

            logger.debug(f"Sending prompt to OpenCode Zen (MiniMax M2.1)")
            response = await zen.generate(
                prompt=prompt,
                model="minimax-m2.1-free",
                max_tokens=4000,
            )

            result = self._parse_response(response, url)
            logger.info(f"OpenCode Zen analysis complete: confidence={result.confidence:.2%}")
            return result

        except ImportError as e:
            logger.warning(f"OpenCode Zen provider not available: {e}, falling back to OpenRouter")
            return await self._analyze_with_openrouter(url)
        except Exception as e:
            logger.error(f"OpenCode Zen analysis failed: {e}")
            raise

    async def _analyze_with_openrouter(self, url: str) -> LLMJobResult:
        """Use OpenRouter API as fallback."""
        try:
            from ...core.llm.openrouter import OpenRouterProvider

            openrouter = OpenRouterProvider()
            is_available = await openrouter.is_available()
            if not is_available:
                logger.warning("OpenRouter not available, trying OpenCode CLI")
                return await self._analyze_with_opencode_cli(url)

            prompt = self.prompt_template.format(url=url)

            logger.debug(f"Sending prompt to OpenRouter (GPT-4o)")
            response = await openrouter.generate(
                prompt=prompt,
                model="openai/gpt-4o",
                max_tokens=4000,
            )

            result = self._parse_response(response, url)
            logger.info(f"OpenRouter analysis complete: confidence={result.confidence:.2%}")
            return result

        except Exception as e:
            logger.error(f"OpenRouter analysis failed: {e}")
            raise

    async def _analyze_with_opencode_cli(self, url: str) -> LLMJobResult:
        """Use OpenCode CLI as final fallback."""
        try:
            from ...core.llm.opencode import OpenCodeProvider

            opencode = OpenCodeProvider()

            prompt = self.prompt_template.format(url=url)

            logger.debug(f"Sending prompt to OpenCode CLI")
            response = await opencode.generate(
                prompt=prompt,
                model="minimax-m2.1-opencode-zen",
                max_tokens=4000,
            )

            result = self._parse_response(response, url)
            logger.info(f"OpenCode CLI analysis complete: confidence={result.confidence:.2%}")
            return result

        except Exception as e:
            logger.error(f"OpenCode CLI analysis failed: {e}")
            return self._create_empty_result(url)

    def _parse_response(self, response: str, url: str) -> LLMJobResult:
        """Parse the LLM response into an LLMJobResult."""
        try:
            json_str = response.strip() if response else ""

            if json_str.startswith("```json"):
                json_str = json_str[7:]
            elif json_str.startswith("```"):
                json_str = json_str[3:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]
            json_str = json_str.strip()

            if not json_str:
                raise ValueError("Empty response from LLM")

            data = json.loads(json_str)

            confidence = float(data.get("confidence", 0.8))
            notes = data.get("notes")

            job = JobDescription(
                id=str(uuid.uuid4()),
                url=url,
                title=data.get("title", "Unknown Position"),
                company=data.get("company", "Unknown Company"),
                location=data.get("location"),
                salary_range=data.get("salary_range"),
                job_type=data.get("job_type"),
                remote=data.get("remote"),
                description=data.get("description", ""),
                requirements=data.get("requirements", []),
                nice_to_have=data.get("nice_to_have", []),
                responsibilities=data.get("responsibilities", []),
                skills_required=self._parse_skills(data.get("skills_required", [])),
                keywords=self._extract_keywords(data.get("description", "")),
                scraped_at=datetime.now(),
            )

            return LLMJobResult(
                job=job,
                confidence=confidence,
                notes=notes,
                extraction_method="llm-url-analysis",
            )

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            logger.debug(f"Response was: {str(response)[:500]}...")

            return self._create_empty_result(url)

    def _parse_skills(self, skills: list) -> list[str]:
        """Parse and normalize skills list."""
        if not skills:
            return []
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",")]
        return [s.strip() for s in skills if s.strip()]

    def _extract_keywords(self, description: str) -> list[str]:
        """Extract general keywords from description."""
        keywords = []
        keyword_patterns = [
            r"agile",
            r"scrum",
            r"devops",
            r"ci/cd",
            r"remote",
            r"hybrid",
            r"leadership",
            r"senior",
            r"junior",
            r"lead",
            r"full.?stack",
            r"back.?end",
            r"front.?end",
        ]

        description_lower = description.lower()
        for pattern in keyword_patterns:
            if re.search(pattern, description_lower):
                match = re.search(pattern, description_lower)
                if match:
                    keywords.append(match.group())

        return list(set(keywords))

    def _create_empty_result(self, url: str) -> LLMJobResult:
        """Create an empty result for error cases."""
        job = JobDescription(
            id=str(uuid.uuid4()),
            url=url,
            title="Unknown Position",
            company="Unknown Company",
            description="",
            scraped_at=datetime.now(),
        )

        return LLMJobResult(
            job=job,
            confidence=0.0,
            notes="Failed to parse LLM response - all providers failed",
            extraction_method="llm-url-analysis",
        )


def create_llm_url_analyzer(llm_provider=None) -> LLMUrlAnalyzer:
    """Factory function to create an LLM URL analyzer."""
    return LLMUrlAnalyzer(llm_provider)
