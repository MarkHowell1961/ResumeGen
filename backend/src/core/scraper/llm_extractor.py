"""
LLM-based job extractor for when heuristic extraction fails or as a comparison.

This module provides LLM-powered extraction of job data from raw HTML or text content.
"""

import json
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

LLM_EXTRACTION_PROMPT = """You are a job posting analyzer. Extract structured information from the following job description.

## Task
Extract the following fields from the job description text. If a field cannot be determined, set it to null or empty.

## Output Format
Return a JSON object with:
- title: The job title/position (e.g., "Software Engineer", "Product Manager")
- company: The company name
- location: The work location (city, state, or "Remote")
- description: A summary of the role and responsibilities (2-3 paragraphs)
- requirements: List of required qualifications (3-10 items)
- nice_to_have: List of preferred/nice-to-have qualifications (2-5 items)
- responsibilities: List of key responsibilities (3-8 items)
- skills_required: List of technical skills mentioned (5-15 items)
- job_type: Employment type ("full-time", "part-time", "contract", "internship")
- remote: Work arrangement ("remote", "hybrid", "on-site", or null if not specified)

## Rules
1. Be concise but thorough
2. Only include items explicitly mentioned in the text
3. For lists, use short phrases not full sentences
4. Return valid JSON only, no additional text
5. If unsure about something, set it to null

## Job Description Text:
{job_text}

## Output:
"""


class ExtractedField:
    """A single field extracted from a source with confidence."""

    def __init__(self, value, confidence: float = 0.0, source: str = "heuristic"):
        self.value = value
        self.confidence = confidence
        self.source = source


class ExtractionResult:
    """Result from a single extraction method."""

    def __init__(
        self,
        title=None,
        company=None,
        location=None,
        description=None,
        requirements=None,
        nice_to_have=None,
        responsibilities=None,
        skills_required=None,
        job_type=None,
        remote=None,
    ):
        self.title = title or ExtractedField(None, 0.0, "llm")
        self.company = company or ExtractedField(None, 0.0, "llm")
        self.location = location or ExtractedField(None, 0.0, "llm")
        self.description = description or ExtractedField("", 0.0, "llm")
        self.requirements = requirements or ExtractedField([], 0.0, "llm")
        self.nice_to_have = nice_to_have or ExtractedField([], 0.0, "llm")
        self.responsibilities = responsibilities or ExtractedField([], 0.0, "llm")
        self.skills_required = skills_required or ExtractedField([], 0.0, "llm")
        self.job_type = job_type or ExtractedField(None, 0.0, "llm")
        self.remote = remote or ExtractedField(None, 0.0, "llm")


class LLMExtractor:
    """Extract job data using LLM."""

    def __init__(self, llm_provider=None):
        """Initialize the LLM extractor.

        Args:
            llm_provider: An LLM provider instance with a chat method.
                         If None, uses OpenRouter as default.
        """
        self.llm_provider = llm_provider
        self.prompt_template = LLM_EXTRACTION_PROMPT

    async def extract(self, text_content: str, html_content: str = "") -> ExtractionResult:
        """Extract job data using LLM.

        Args:
            text_content: The extracted text content from the page
            html_content: The raw HTML content (optional)

        Returns:
            ExtractionResult with extracted fields and confidence scores
        """
        logger.info("Starting LLM extraction")

        if not text_content or len(text_content) < 100:
            logger.warning("Text content too short for LLM extraction")
            return self._create_empty_result()

        prompt = self.prompt_template.format(job_text=text_content[:8000])

        try:
            if self.llm_provider:
                response = await self._call_llm(prompt)
            else:
                response = await self._call_openrouter(prompt)

            result = self._parse_response(response)
            logger.info(
                f"LLM extraction complete: title='{result.title.value}', confidence={result.title.confidence}"
            )
            return result

        except Exception as e:
            logger.error(f"LLM extraction failed: {e}")
            return self._create_empty_result()

    async def _call_llm(self, prompt: str) -> str:
        """Call the configured LLM provider."""
        try:
            from src.core.llm.factory import get_llm_provider

            provider = get_llm_provider("openrouter")
            response = await provider.chat(
                messages=[{"role": "user", "content": prompt}],
                model="openai/gpt-4o",
                max_tokens=2000,
            )
            return response.content
        except Exception as e:
            logger.warning(f"Could not use configured LLM provider: {e}")
            return await self._call_openrouter(prompt)

    async def _call_openrouter(self, prompt: str) -> str:
        """Call OpenRouter directly as fallback."""
        from openai import AsyncOpenAI

        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY not set")

        client = AsyncOpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")

        response = await client.chat.completions.create(
            model="openai/gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
        )

        return response.choices[0].message.content

    def _parse_response(self, response: str) -> ExtractionResult:
        """Parse the LLM response into an ExtractionResult."""
        try:
            json_str = response.strip()
            if json_str.startswith("```json"):
                json_str = json_str[7:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]
            json_str = json_str.strip()

            data = json.loads(json_str)

            return ExtractionResult(
                title=ExtractedField(data.get("title"), 0.9, "llm"),
                company=ExtractedField(data.get("company"), 0.9, "llm"),
                location=ExtractedField(data.get("location"), 0.85, "llm"),
                description=ExtractedField(data.get("description", ""), 0.9, "llm"),
                requirements=ExtractedField(data.get("requirements", []), 0.85, "llm"),
                nice_to_have=ExtractedField(data.get("nice_to_have", []), 0.8, "llm"),
                responsibilities=ExtractedField(data.get("responsibilities", []), 0.85, "llm"),
                skills_required=ExtractedField(data.get("skills_required", []), 0.8, "llm"),
                job_type=ExtractedField(data.get("job_type"), 0.7, "llm"),
                remote=ExtractedField(data.get("remote"), 0.75, "llm"),
            )

        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            logger.debug(f"Response was: {response[:500]}...")
            return self._create_empty_result()

    def _create_empty_result(self) -> ExtractionResult:
        """Create an empty extraction result."""
        return ExtractionResult()


def create_llm_extractor(llm_provider=None) -> LLMExtractor:
    """Factory function to create an LLM extractor."""
    return LLMExtractor(llm_provider)
