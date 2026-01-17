#!/usr/bin/env python3
"""
Diagnostic script for testing job URL scraping.
Tests the full scraping pipeline and reports detailed diagnostics.

Usage:
    python scripts/diagnose_scraping.py <job_url>
    python scripts/diagnose_scraping.py  # Uses default Hudl URL

Example:
    python scripts/diagnose_scraping.py https://job-boards.greenhouse.io/hudl/jobs/7513582
"""

import asyncio
import sys
import time
import json
import re
from pathlib import Path
from datetime import datetime

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright


DEFAULT_TEST_URL = "https://job-boards.greenhouse.io/hudl/jobs/7513582"


class SimpleScrapedContent:
    """Simple ScrapedContent dataclass for standalone use."""

    def __init__(
        self,
        url: str,
        html: str,
        title: str = None,
        text: str = None,
        status_code: int = 200,
        error: str = None,
    ):
        self.url = url
        self.html = html
        self.title = title
        self.text = text
        self.status_code = status_code
        self.error = error


async def fetch_with_playwright(url: str) -> SimpleScrapedContent:
    """Fetch URL using Playwright."""
    from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=True)
    page = await browser.new_page()

    try:
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await asyncio.sleep(2)  # Wait for dynamic content

        html = await page.content()
        title = await page.title()
        text = await page.evaluate("""
            () => {
                const scripts = document.querySelectorAll('script, style, noscript');
                scripts.forEach(s => s.remove());
                return document.body.innerText;
            }
        """)

        return SimpleScrapedContent(url=url, html=html, title=title, text=text)
    except PlaywrightTimeout as e:
        return SimpleScrapedContent(url=url, html="", error=f"Timeout: {e}")
    except Exception as e:
        return SimpleScrapedContent(url=url, html="", error=str(e))
    finally:
        await browser.close()
        await playwright.stop()


def extract_with_heuristics(content: SimpleScrapedContent) -> dict:
    """Extract job data using heuristics."""
    soup = BeautifulSoup(content.html, "html.parser")

    result = {
        "title": None,
        "company": None,
        "location": None,
        "description": "",
        "requirements": [],
        "nice_to_have": [],
        "responsibilities": [],
        "skills": [],
        "keywords": [],
        "warnings": [],
        "confidence": 0.0,
    }

    # Check for JSON-LD
    scripts = soup.find_all("script", type="application/ld+json")
    jsonld_found = len(scripts) > 0
    result["warnings"].append(f"JSON-LD scripts found: {len(scripts)}")

    for script in scripts:
        try:
            data = json.loads(script.string or "")
            if isinstance(data, list):
                for item in data:
                    if item.get("@type") == "JobPosting":
                        data = item
                        break
            if data.get("@type") == "JobPosting":
                result["title"] = data.get("title", "")
                result["company"] = data.get("hiringOrganization", {}).get("name", "")
                result["description"] = BeautifulSoup(
                    data.get("description", ""), "html.parser"
                ).get_text(separator=" ")
                result["warnings"].append("Extracted from JSON-LD")
                result["confidence"] = 0.95
        except (json.JSONDecodeError, KeyError, TypeError):
            continue

    # Heuristic extraction
    if not result["title"] or result["confidence"] < 0.5:
        # Try h1 selectors
        h1 = soup.select_one("h1")
        if h1:
            result["title"] = h1.get_text(strip=True)
            result["warnings"].append("Title extracted from h1")

        # Fall back to page title
        if not result["title"] and content.title:
            cleaned = re.split(r"\s*[-|]\s*", content.title)[0].strip()
            result["title"] = cleaned
            result["warnings"].append("Title extracted from page title")

        # Try company from meta tags
        for meta in soup.find_all("meta"):
            prop = meta.get("property") or meta.get("name")
            if prop in ["og:site_name", "twitter:site"]:
                result["company"] = meta.get("content")
                break

        if not result["company"]:
            result["company"] = "Unknown Company"
            result["warnings"].append("Company name not found")

    # Extract description from article or main
    if not result["description"] or result["confidence"] < 0.5:
        article = soup.select_one(
            "article, main, [class*='description'], [class*='content']"
        )
        if article:
            result["description"] = article.get_text(separator="\n", strip=True)
            result["warnings"].append("Description extracted from DOM")

        if not result["description"]:
            result["description"] = content.text or ""
            result["warnings"].append("Description extracted from full text")

    # Calculate confidence
    score = 0.0
    if result["title"] and result["title"] != "Unknown Position":
        score += 0.3
    if result["company"] and result["company"] != "Unknown Company":
        score += 0.2
    if result["description"] and len(result["description"]) > 200:
        score += 0.3
    if result["description"] and len(result["description"]) > 500:
        score += 0.2
    result["confidence"] = min(score, 1.0)

    # Extract skills (simple keyword matching)
    tech_skills = [
        "python",
        "javascript",
        "typescript",
        "java",
        "c#",
        "go",
        "rust",
        "ruby",
        "php",
        "react",
        "vue",
        "angular",
        "node.js",
        "django",
        "flask",
        "spring",
        "sql",
        "postgresql",
        "mysql",
        "mongodb",
        "redis",
        "aws",
        "azure",
        "gcp",
        "docker",
        "kubernetes",
        "graphql",
        "rest",
        "api",
        "microservices",
    ]
    desc_lower = result["description"].lower()
    for skill in tech_skills:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, desc_lower):
            result["skills"].append(skill.title() if skill.islower() else skill.upper())

    result["skills"] = list(set(result["skills"]))

    return result


async def diagnose_scraping(url: str = DEFAULT_TEST_URL) -> dict:
    """Run full diagnostic on a job URL."""
    results = {
        "url": url,
        "timestamp": datetime.now().isoformat(),
        "steps": [],
        "success": False,
        "error": None,
    }

    print(f"\n{'=' * 70}")
    print(f"DIAGNOSTIC: Job URL Scraping")
    print(f"{'=' * 70}")
    print(f"URL: {url}")
    print(f"Time: {results['timestamp']}")
    print()

    try:
        print("Step 1: Initializing Playwright...")
        start_time = time.time()
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(headless=True)
        init_time = time.time() - start_time
        results["steps"].append(
            {
                "step": "init_playwright",
                "success": True,
                "duration_ms": round(init_time * 1000, 2),
            }
        )
        print(f"  [OK] Playwright initialized in {init_time:.2f}s")

        print(f"\nStep 2: Fetching page (this may take up to 30s)...")
        fetch_start = time.time()
        page = await browser.new_page()
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await asyncio.sleep(2)  # Wait for dynamic content

        html = await page.content()
        title = await page.title()
        text = await page.evaluate("""
            () => {
                const scripts = document.querySelectorAll('script, style, noscript');
                scripts.forEach(s => s.remove());
                return document.body.innerText;
            }
        """)
        fetch_time = time.time() - fetch_start

        results["steps"].append(
            {
                "step": "fetch",
                "success": True,
                "duration_ms": round(fetch_time * 1000, 2),
                "html_length": len(html),
                "text_length": len(text),
                "title": title,
            }
        )

        print(f"  [OK] Page fetched in {fetch_time:.2f}s")
        print(f"  - HTML length: {len(html):,} chars")
        print(f"  - Text length: {len(text):,} chars")
        print(f"  - Title: {title}")

        print(f"\nStep 3: Analyzing HTML structure...")
        analysis_start = time.time()

        soup = BeautifulSoup(html, "html.parser")
        jsonld_scripts = soup.find_all("script", type="application/ld+json")
        has_jsonld = len(jsonld_scripts) > 0

        analysis = {
            "has_jsonld": has_jsonld,
            "jsonld_count": len(jsonld_scripts),
            "has_h1": bool(soup.select_one("h1")),
            "has_article": bool(soup.select_one("article")),
            "has_main": bool(soup.select_one("main")),
            "html_preview": html[:500],
            "text_preview": text[:500],
        }
        results["html_analysis"] = analysis
        analysis_time = time.time() - analysis_start
        results["steps"].append(
            {
                "step": "analyze",
                "success": True,
                "duration_ms": round(analysis_time * 1000, 2),
            }
        )
        print(f"  [OK] Analysis completed in {analysis_time:.2f}s")
        print(f"  - JSON-LD found: {has_jsonld} ({len(jsonld_scripts)} scripts)")
        print(f"  - Has <h1>: {analysis['has_h1']}")
        print(f"  - Has <article>: {analysis['has_article']}")
        print(f"  - Has <main>: {analysis['has_main']}")

        # Parse JSON-LD for details
        if has_jsonld:
            for i, script in enumerate(jsonld_scripts):
                try:
                    data = json.loads(script.string or "")
                    if isinstance(data, list):
                        for item in data:
                            if item.get("@type") == "JobPosting":
                                data = item
                                break
                    if data.get("@type") == "JobPosting":
                        print(f"\n  JSON-LD JobPosting found:")
                        print(f"    - Title: {data.get('title', 'N/A')}")
                        print(
                            f"    - Company: {data.get('hiringOrganization', {}).get('name', 'N/A')}"
                        )
                        desc_preview = (
                            data.get("description", "")[:200]
                            if data.get("description")
                            else "N/A"
                        )
                        print(f"    - Description: {desc_preview}...")
                        break
                except Exception as e:
                    print(f"  Error parsing JSON-LD script {i}: {e}")

        print(f"\nStep 4: Extracting job data...")
        extract_start = time.time()
        extracted = extract_with_heuristics(
            SimpleScrapedContent(url=url, html=html, title=title, text=text)
        )
        extract_time = time.time() - extract_start
        results["steps"].append(
            {
                "step": "extract",
                "success": True,
                "duration_ms": round(extract_time * 1000, 2),
                "confidence": extracted["confidence"],
                "warnings": extracted["warnings"],
            }
        )

        print(f"  [OK] Extraction completed in {extract_time:.2f}s")
        print(f"  - Confidence: {extracted['confidence']:.2%}")
        print(f"  - Title: {extracted['title']}")
        print(f"  - Company: {extracted['company']}")
        print(f"  - Description length: {len(extracted['description']):,} chars")
        print(f"  - Requirements: {len(extracted['requirements'])} items")
        print(f"  - Skills: {len(extracted['skills'])} items")

        if extracted["warnings"]:
            print(f"\n  Warnings:")
            for warning in extracted["warnings"]:
                print(f"    ! {warning}")

        results["extraction"] = {
            "confidence": extracted["confidence"],
            "warnings": extracted["warnings"],
            "data": {k: v for k, v in extracted.items() if k not in ["warnings"]},
        }

        if extracted["description"]:
            print(f"\n  Description preview (first 300 chars):")
            print(f"  {extracted['description'][:300]}...")

        if extracted["skills"]:
            print(f"\n  Skills found:")
            for skill in extracted["skills"][:10]:
                print(f"    - {skill}")
            if len(extracted["skills"]) > 10:
                print(f"    ... and {len(extracted['skills']) - 10} more")

        await browser.close()
        await playwright.stop()

        total_time = sum(s.get("duration_ms", 0) for s in results["steps"]) / 1000
        results["success"] = extracted["confidence"] > 0 or bool(
            extracted["description"]
        )

        print(f"\n{'=' * 70}")
        print(f"SUMMARY")
        print(f"{'=' * 70}")
        print(f"Total time: {total_time:.2f}s")
        print(f"Confidence: {extracted['confidence']:.2%}")
        print(f"Success: {'[OK]' if results['success'] else '[FAIL]'}")

        if extracted["confidence"] < 0.3:
            print(f"\n[WARNING] LOW CONFIDENCE DETECTED")
            print(f"The extraction may have failed or returned minimal data.")
            print(f"Possible issues:")
            if not has_jsonld:
                print(f"  - No JSON-LD structured data found")
            if not extracted["title"]:
                print(f"  - Job title not detected")
            if not extracted["company"] or extracted["company"] == "Unknown Company":
                print(f"  - Company name not detected")
            if not extracted["description"]:
                print(f"  - Job description not extracted")

        print(f"\n{'=' * 70}")

    except Exception as e:
        results["error"] = str(e)
        results["success"] = False
        print(f"\n[ERROR] {e}")
        import traceback

        traceback.print_exc()

    return results


def print_results_json(results: dict):
    """Print results as formatted JSON."""
    print(f"\n{'=' * 70}")
    print(f"RAW RESULTS (JSON)")
    print(f"{'=' * 70}")
    print(json.dumps(results, indent=2, default=str))


async def main():
    """Main entry point."""
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TEST_URL

    print("Job URL Scraping Diagnostic Tool")
    print("-" * 40)

    results = await diagnose_scraping(url)

    if "--json" in sys.argv:
        print_results_json(results)

    return results


if __name__ == "__main__":
    asyncio.run(main())
