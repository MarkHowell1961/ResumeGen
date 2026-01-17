from ...models import JobDescription, JobParseResponse
from .playwright_scraper import get_scraper, cleanup_scraper
from .job_extractor import JobExtractor


class JobScraper:
    """High-level interface for scraping and parsing job descriptions.

    Combines web scraping with content extraction to produce
    structured job description data from career page URLs.
    """

    def __init__(self):
        self.extractor = JobExtractor()

    async def parse_url(self, url: str) -> JobParseResponse:
        """Parse a job posting URL and extract structured data.

        Args:
            url: The job posting URL to parse

        Returns:
            JobParseResponse with extracted job data, confidence score,
            and any warnings encountered during parsing
        """
        # Get the scraper
        scraper = await get_scraper()

        # Fetch the page
        content = await scraper.fetch(url)

        # Extract job data
        response = self.extractor.extract(content)

        # Ensure URL is set correctly
        response.job.url = url

        return response

    async def cleanup(self) -> None:
        """Clean up scraper resources."""
        await cleanup_scraper()


# Singleton instance
_job_scraper: JobScraper | None = None


def get_job_scraper() -> JobScraper:
    """Get or create the global job scraper instance."""
    global _job_scraper
    if _job_scraper is None:
        _job_scraper = JobScraper()
    return _job_scraper


async def parse_job_url(url: str) -> JobParseResponse:
    """Convenience function to parse a job URL.

    Args:
        url: The job posting URL to parse

    Returns:
        JobParseResponse with extracted job data
    """
    scraper = get_job_scraper()
    return await scraper.parse_url(url)
