import asyncio
import logging
from typing import Optional

from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout

from .base import BaseScraper, ScrapedContent

logger = logging.getLogger(__name__)


class PlaywrightScraper(BaseScraper):
    """Playwright-based scraper for JavaScript-heavy pages.

    Uses a headless browser to render pages that require JavaScript execution.
    Ideal for modern React/Vue career pages.
    """

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 30000,
        wait_for_idle: bool = True,
    ):
        """Initialize the scraper.

        Args:
            headless: Run browser in headless mode
            timeout: Page load timeout in milliseconds
            wait_for_idle: Wait for network to be idle before extracting
        """
        self.headless = headless
        self.timeout = timeout
        self.wait_for_idle = wait_for_idle
        self._playwright = None
        self._browser: Optional[Browser] = None

    async def _ensure_browser(self) -> Browser:
        """Ensure browser is initialized."""
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
            )
        return self._browser

    async def fetch(self, url: str) -> ScrapedContent:
        """Fetch and render a page using Playwright.

        Args:
            url: The URL to fetch

        Returns:
            ScrapedContent with rendered HTML and extracted text
        """
        logger.info(f"Fetching URL: {url}")
        fetch_start = asyncio.get_event_loop().time()

        try:
            browser = await self._ensure_browser()
            page = await browser.new_page()

            try:
                logger.debug(f"Navigating to {url} with timeout {self.timeout}ms")
                await page.goto(url, timeout=self.timeout, wait_until="domcontentloaded")

                logger.debug("Waiting for network to be idle")
                if self.wait_for_idle:
                    try:
                        await page.wait_for_load_state("networkidle", timeout=10000)
                    except PlaywrightTimeout:
                        logger.warning("Network did not reach idle state, continuing anyway")

                await asyncio.sleep(1)

                html = await page.content()
                title = await page.title()

                text = await page.evaluate("""
                    () => {
                        const scripts = document.querySelectorAll('script, style, noscript');
                        scripts.forEach(s => s.remove());
                        return document.body.innerText;
                    }
                """)

                fetch_time = asyncio.get_event_loop().time() - fetch_start
                html_length = len(html)
                text_length = len(text) if text else 0

                logger.info(f"Successfully fetched {url} in {fetch_time:.2f}s")
                logger.info(f"  - HTML length: {html_length:,} chars")
                logger.info(f"  - Text length: {text_length:,} chars")
                logger.info(f"  - Title: {title}")

                return ScrapedContent(
                    url=url,
                    html=html,
                    title=title,
                    text=text,
                    status_code=200,
                )

            finally:
                await page.close()

        except PlaywrightTimeout as e:
            fetch_time = asyncio.get_event_loop().time() - fetch_start
            logger.error(f"Timeout loading {url} after {fetch_time:.2f}s: {e}")
            return ScrapedContent(
                url=url,
                html="",
                error=f"Timeout loading page: {e}",
                status_code=408,
            )
        except Exception as e:
            fetch_time = asyncio.get_event_loop().time() - fetch_start
            logger.error(f"Failed to fetch {url} after {fetch_time:.2f}s: {e}")
            return ScrapedContent(
                url=url,
                html="",
                error=f"Failed to fetch page: {e}",
                status_code=500,
            )

    async def close(self) -> None:
        """Close browser and cleanup."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None


# Singleton instance for reuse
_scraper_instance: Optional[PlaywrightScraper] = None


async def get_scraper() -> PlaywrightScraper:
    """Get or create the global scraper instance."""
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = PlaywrightScraper()
    return _scraper_instance


async def cleanup_scraper() -> None:
    """Cleanup the global scraper instance."""
    global _scraper_instance
    if _scraper_instance:
        await _scraper_instance.close()
        _scraper_instance = None
