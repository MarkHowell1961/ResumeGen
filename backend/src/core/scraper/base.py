from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ScrapedContent:
    """Raw content from a web page."""

    url: str
    html: str
    title: str | None = None
    text: str | None = None  # Extracted text content
    status_code: int = 200
    error: str | None = None


class BaseScraper(ABC):
    """Abstract base class for web scrapers."""

    @abstractmethod
    async def fetch(self, url: str) -> ScrapedContent:
        """Fetch content from a URL.

        Args:
            url: The URL to fetch

        Returns:
            ScrapedContent with the fetched data
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """Clean up resources."""
        pass
