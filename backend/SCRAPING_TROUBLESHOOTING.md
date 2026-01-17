# Job Scraping Troubleshooting Guide

This document helps diagnose and resolve issues with job URL scraping in ResumeGen.

## Quick Diagnostics

Run the diagnostic script to test scraping:

```bash
python scripts/diagnose_scraping.py <job_url>
python scripts/diagnose_scraping.py  # Uses default Hudl URL
```

## Common Issues

### 1. "Browser doesn't exist" Error

**Problem:** Playwright browser not installed
```
playwright._impl._errors.Error: BrowserType.launch: Executable doesn't exist
```

**Solution:**
```bash
playwright install chromium
```

### 2. 0% Scraped / Empty Results

**Problem:** The scraper returns confidence 0% or very low extraction

**Diagnosis:**
1. Check if page has JSON-LD structured data
2. Check if CSS selectors match the page structure
3. Verify the page isn't blocking bots

**Solutions:**
1. Use the LLM fallback option (`use_llm_fallback: true`)
2. Try a different job posting URL
3. Check the application logs for warnings

### 3. Company Name Not Found

**Problem:** Company extraction returns "Unknown Company"

**Cause:** Greenhouse and other job boards often don't include company name in standard selectors.

**Solution:** The extractor now tries:
- CSS selectors on the page
- Meta tags (og:site_name, twitter:site)
- URL domain parsing (e.g., `hudl` from `job-boards.greenhouse.io/hudl`)

### 4. Low Confidence Score

**Problem:** Confidence < 50% even though data was extracted

**Cause:** Confidence is calculated based on:
- Title found (30%)
- Company found (20%)
- Description > 200 chars (30%)
- Description > 500 chars (20%)

**Solution:** Use LLM fallback for better extraction confidence.

## Supported Job Boards

| Job Board | JSON-LD | CSS Selectors | Notes |
|-----------|---------|---------------|-------|
| Greenhouse | Rare | Good | Company may need URL extraction |
| Lever | Sometimes | Good | Good structured data |
| Workable | Sometimes | Good | Often has JSON-LD |
| LinkedIn | No | Poor | Requires special handling |
| Indeed | No | Good | May block bots |

## Running Tests

```bash
# Run all integration tests
uv run pytest tests/integration/test_job_scraping.py -v

# Run a specific test
uv run pytest tests/integration/test_job_scraping.py::test_hudl_greenhouse_scraping -v -s

# Run with detailed output
uv run pytest tests/integration/test_job_scraping.py -v --tb=long
```

## Viewing Logs

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

Or set environment variable:
```bash
LOG_LEVEL=DEBUG python scripts/diagnose_scraping.py
```

## LLM Fallback

When heuristic extraction fails, ResumeGen can use LLM to extract job data:

```python
from src.core.scraper.llm_extractor import create_llm_extractor

extractor = create_llm_extractor()
result = await extractor.extract(text_content, html_content)
```

Requires `OPENROUTER_API_KEY` environment variable.

## Performance

Typical scraping times:
- Page fetch: 2-5 seconds
- HTML parsing: < 0.1 seconds
- Heuristic extraction: < 0.1 seconds
- LLM extraction: 3-10 seconds (if used)

Total with LLM: 5-15 seconds
Total without LLM: 2-5 seconds
