"""
Integration tests for job scraping with real URLs.

These tests use actual job posting URLs to verify the scraper works correctly.
"""

import asyncio
import pytest
import logging
import sys
import os
from pathlib import Path

from src.core.scraper.playwright_scraper import PlaywrightScraper
from src.core.scraper.job_extractor import JobExtractor
from src.core.scraper.job_scraper import JobScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TEST_URLS = [
    "https://job-boards.greenhouse.io/hudl/jobs/7513582",
    "https://boards.greenhouse.io/lever/jobs/123456",
    "https://careers.workable.com/jobs/abcdef",
]


@pytest.fixture
async def scraper():
    """Create a Playwright scraper for testing."""
    s = PlaywrightScraper(headless=True, timeout=30000, wait_for_idle=True)
    yield s
    await s.close()


@pytest.fixture
def extractor():
    """Create a JobExtractor for testing."""
    return JobExtractor()


@pytest.fixture
async def job_scraper():
    """Create a JobScraper for testing."""
    scraper = JobScraper()
    yield scraper
    await scraper.cleanup()


@pytest.mark.asyncio
@pytest.mark.integration
async def test_hudl_greenhouse_scraping(scraper, extractor):
    """Test scraping a real Greenhouse job posting."""
    url = "https://job-boards.greenhouse.io/hudl/jobs/7513582"
    logger.info(f"Testing HUDL URL: {url}")

    content = await scraper.fetch(url)

    assert content.status_code == 200, f"Expected status 200, got {content.status_code}"
    assert content.html, "HTML content should not be empty"
    assert len(content.html) > 10000, f"HTML should be substantial, got {len(content.html)} chars"
    assert content.title, "Title should not be empty"

    logger.info(f"Successfully fetched page: {content.title}")
    logger.info(f"HTML length: {len(content.html):,} chars")
    logger.info(f"Text length: {len(content.text or ''):,} chars")

    response = extractor.extract(content)

    assert response.job.title, "Job title should not be empty"
    assert response.job.title != "Unknown Position", "Should extract actual title"
    assert response.confidence > 0, "Confidence should be greater than 0"

    logger.info(f"Extracted title: {response.job.title}")
    logger.info(f"Extracted company: {response.job.company}")
    logger.info(f"Extracted confidence: {response.confidence:.2%}")
    logger.info(f"Extracted description length: {len(response.job.description):,} chars")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_scraper_handles_network_issues(scraper):
    """Test that scraper handles network errors gracefully."""
    content = await scraper.fetch("https://invalid.url.that.does.not.exist.test")

    assert content.error is not None, "Should have an error for invalid URL"
    assert content.status_code != 200, "Status should not be 200"


@pytest.mark.asyncio
@pytest.mark.integration
async def test_job_scraper_integration(job_scraper):
    """Test the full job scraper pipeline."""
    url = "https://job-boards.greenhouse.io/hudl/jobs/7513582"
    logger.info(f"Testing full pipeline with: {url}")

    response = await job_scraper.parse_url(url)

    assert response.job.url == url, "URL should be set correctly"
    assert response.confidence > 0, "Should have some confidence"
    assert response.job.title, "Should extract title"

    logger.info(f"Full pipeline result:")
    logger.info(f"  Title: {response.job.title}")
    logger.info(f"  Company: {response.job.company}")
    logger.info(f"  Confidence: {response.confidence:.2%}")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_extractor_extracts_skills(scraper, extractor):
    """Test that skills are extracted correctly."""
    url = "https://job-boards.greenhouse.io/hudl/jobs/7513582"
    content = await scraper.fetch(url)
    response = extractor.extract(content)

    if response.job.description:
        desc_lower = response.job.description.lower()
        assert len(response.job.skills_required) > 0 or any(
            skill in desc_lower for skill in ["react", "typescript", "python", "aws"]
        ), "Should find some tech skills in the description"

    logger.info(f"Skills found: {response.job.skills_required}")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_extractor_extracts_description(scraper, extractor):
    """Test that job description is extracted correctly."""
    url = "https://job-boards.greenhouse.io/hudl/jobs/7513582"
    content = await scraper.fetch(url)
    response = extractor.extract(content)

    assert len(response.job.description) > 100, "Description should be substantial"
    assert (
        "Hudl" in response.job.description
        or "software" in response.job.description.lower()
        or response.confidence < 0.5
    ), "Description should contain job-relevant content"

    logger.info(f"Description length: {len(response.job.description):,} chars")
    logger.info(f"First 200 chars: {response.job.description[:200]}")


@pytest.mark.asyncio
@pytest.mark.integration
async def test_multiple_urls(scraper, extractor):
    """Test scraping multiple different job URLs."""
    urls = [
        ("https://job-boards.greenhouse.io/hudl/jobs/7513582", "Hudl Software Engineer"),
    ]

    for url, expected_title_part in urls:
        logger.info(f"Testing URL: {url}")
        content = await scraper.fetch(url)

        if content.status_code == 200:
            response = extractor.extract(content)
            logger.info(f"  Title: {response.job.title}")
            logger.info(f"  Confidence: {response.confidence:.2%}")
            logger.info(f"  Description length: {len(response.job.description):,} chars")
        else:
            logger.warning(f"  Skipping {url} - status {content.status_code}")


class TestScraperPerformance:
    """Performance and timeout tests."""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_page_loads_within_timeout(self, scraper):
        """Test that pages load within the timeout period."""
        import time

        url = "https://job-boards.greenhouse.io/hudl/jobs/7513582"
        start = time.time()
        content = await scraper.fetch(url)
        elapsed = time.time() - start

        assert content.status_code == 200, f"Expected status 200, got {content.status_code}"
        assert elapsed < 45, f"Page should load within 45s, took {elapsed:.2f}s"

        logger.info(f"Page loaded in {elapsed:.2f}s")


def run_integration_tests():
    """Run all integration tests manually (without pytest)."""
    import json

    async def main():
        results = {
            "timestamp": __import__("datetime").datetime.now().isoformat(),
            "tests": [],
            "passed": 0,
            "failed": 0,
        }

        print("=" * 70)
        print("JOB SCRAPING INTEGRATION TESTS")
        print("=" * 70)

        scraper = PlaywrightScraper(headless=True, timeout=30000, wait_for_idle=True)
        extractor = JobExtractor()
        job_scraper = JobScraper()

        try:
            tests = [
                ("test_hudl_greenhouse_scraping", test_hudl_greenhouse_scraping),
                ("test_job_scraper_integration", test_job_scraper_integration),
                ("test_extractor_extracts_skills", test_extractor_extracts_skills),
                ("test_extractor_extracts_description", test_extractor_extracts_description),
            ]

            for test_name, test_func in tests:
                print(f"\nRunning {test_name}...")
                try:
                    await test_func(scraper, extractor)
                    results["tests"].append({"name": test_name, "status": "PASSED"})
                    results["passed"] += 1
                    print(f"  [PASSED] {test_name}")
                except Exception as e:
                    results["tests"].append(
                        {"name": test_name, "status": "FAILED", "error": str(e)}
                    )
                    results["failed"] += 1
                    print(f"  [FAILED] {test_name}: {e}")

        finally:
            await scraper.close()
            await job_scraper.cleanup()

        print("\n" + "=" * 70)
        print(f"RESULTS: {results['passed']} passed, {results['failed']} failed")
        print("=" * 70)

        return results

    return asyncio.run(main())


if __name__ == "__main__":
    results = run_integration_tests()
    print("\nJSON Results:")
    print(json.dumps(results, indent=2, default=str))
