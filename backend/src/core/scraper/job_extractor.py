import json
import logging
import re
import uuid
from datetime import datetime
from typing import Optional

from bs4 import BeautifulSoup, Tag

from ...models import JobDescription, JobParseResponse
from .base import ScrapedContent

logger = logging.getLogger(__name__)


class JobExtractor:
    """Extract job description data from scraped web pages.

    Uses heuristics and common patterns to extract:
    - Job title
    - Company name
    - Location
    - Requirements (must-have)
    - Nice-to-haves
    - Responsibilities
    - Skills/keywords
    """

    # Common CSS selectors for job content
    TITLE_SELECTORS = [
        'h1[class*="title"]',
        'h1[class*="job"]',
        '[class*="job-title"]',
        '[class*="jobtitle"]',
        '[data-testid*="title"]',
        "h1",
        ".posting-header h1",
        ".job-header h1",
        ".job-title h1",
        '[class*="posting-title"]',
        '[class*="position-title"]',
    ]

    COMPANY_SELECTORS = [
        '[class*="company-name"]',
        '[class*="companyname"]',
        '[class*="employer"]',
        '[data-testid*="company"]',
        '[class*="organization"]',
        '[class*="brand"]',
        '[class*="logo"]',
        ".back-to-jobs a",
        ".company-header a",
        '[class*="back-link"] a',
        ".nav-back a",
        ".board-logo a",
        '[class*="company-logo"] img',
        ".site-name",
        '[rel="home"]',
        '[class*="site-branding"]',
    ]

    LOCATION_SELECTORS = [
        '[class*="location"]',
        '[class*="job-location"]',
        '[data-testid*="location"]',
        '[class*="address"]',
        '[class*="city"]',
        '[class*="region"]',
        '[class*="country"]',
        '[class*="timezone"]',
        '[class*="work-location"]',
        ".posting-location",
        ".job-location",
        '[class*="geo"]',
    ]

    DESCRIPTION_SELECTORS = [
        '[class*="description"]',
        '[class*="job-details"]',
        '[class*="job-content"]',
        '[class*="posting-content"]',
        '[class*="job-body"]',
        '[class*="posting-body"]',
        '[class*="content-body"]',
        "article",
        "main",
        ".posting-section",
        '[class*="job-summary"]',
        '[class*="about-role"]',
    ]

    COMPANY_SELECTORS = [
        '[class*="company-name"]',
        '[class*="companyname"]',
        '[class*="employer"]',
        '[data-testid*="company"]',
        '[class*="organization"]',
        '[class*="brand"]',
        '[class*="logo"]',
        ".back-to-jobs a",
        ".company-header a",
        '[class*="back-link"] a',
        ".nav-back a",
    ]

    LOCATION_SELECTORS = [
        '[class*="location"]',
        '[class*="job-location"]',
        '[data-testid*="location"]',
        '[class*="address"]',
        '[class*="city"]',
        '[class*="region"]',
    ]

    DESCRIPTION_SELECTORS = [
        '[class*="description"]',
        '[class*="job-details"]',
        '[class*="job-content"]',
        '[class*="posting-content"]',
        "article",
        "main",
    ]

    # Patterns for identifying requirement sections
    REQUIREMENT_PATTERNS = [
        r"requirements?",
        r"qualifications?",
        r"what you.*(need|bring|have)",
        r"must.*(have|possess)",
        r"you.*(should|must|need)",
        r"required.*skills?",
        r"minimum.*requirements?",
        r"you bring",
        r"you have",
        r"what we're looking for",
        r"your experience",
        r"your background",
        r"who you are",
        r"about you",
        r"about the role",
        r"must-haves",
        r"what you'll need",
    ]

    NICE_TO_HAVE_PATTERNS = [
        r"nice.*(to|have)",
        r"preferred",
        r"bonus",
        r"plus",
        r"ideal(ly)?",
        r"optional",
        r"desired",
        r"would be great",
        r"extra credit",
        r"would be a plus",
        r"even better",
        r"great to have",
    ]

    RESPONSIBILITY_PATTERNS = [
        r"responsibilities",
        r"what you.*(do|will)",
        r"role.*includes?",
        r"you.*(will|would)",
        r"duties",
        r"key.*responsibilities",
        r"what you'll do",
        r"your role",
        r"job duties",
        r"day-to-day",
        r"you'll be responsible",
        r"about the job",
    ]

    # Common tech skills for extraction
    TECH_SKILLS = {
        # Languages
        "python",
        "javascript",
        "typescript",
        "java",
        "c++",
        "c#",
        "go",
        "golang",
        "rust",
        "ruby",
        "php",
        "swift",
        "kotlin",
        "scala",
        "r",
        "perl",
        "shell",
        "bash",
        # Frontend
        "react",
        "vue",
        "angular",
        "svelte",
        "next.js",
        "nextjs",
        "nuxt",
        "html",
        "css",
        "sass",
        "less",
        "tailwind",
        "bootstrap",
        "jquery",
        "webpack",
        "vite",
        "rollup",
        "esbuild",
        # Backend
        "node.js",
        "nodejs",
        "express",
        "fastapi",
        "django",
        "flask",
        "spring",
        "rails",
        ".net",
        "asp.net",
        "laravel",
        "symfony",
        "gin",
        "echo",
        # Databases
        "sql",
        "postgresql",
        "postgres",
        "mysql",
        "mongodb",
        "redis",
        "elasticsearch",
        "dynamodb",
        "cassandra",
        "oracle",
        "sqlite",
        "mariadb",
        "firebase",
        "supabase",
        # Cloud
        "aws",
        "azure",
        "gcp",
        "google cloud",
        "heroku",
        "vercel",
        "netlify",
        "docker",
        "kubernetes",
        "k8s",
        "terraform",
        "ansible",
        "pulumi",
        "cloudformation",
        # Tools
        "git",
        "github",
        "gitlab",
        "bitbucket",
        "jira",
        "confluence",
        "jenkins",
        "circleci",
        "github actions",
        "travis ci",
        " Argo CD",
        # Data
        "machine learning",
        "ml",
        "ai",
        "data science",
        "pandas",
        "numpy",
        "tensorflow",
        "pytorch",
        "spark",
        "hadoop",
        "kafka",
        "airflow",
        "dbt",
        # Other
        "graphql",
        "rest",
        "api",
        "microservices",
        "agile",
        "scrum",
        "jira",
        "ci/cd",
        "devops",
        "sre",
        "oauth",
        "jwt",
        "grpc",
        "websocket",
    }

    def __init__(self):
        self.warnings: list[str] = []

    def extract(self, content: ScrapedContent) -> JobParseResponse:
        """Extract job data from scraped content.

        Args:
            content: The scraped page content

        Returns:
            JobParseResponse with extracted job data
        """
        self.warnings = []
        logger.info(f"Extracting job data from {content.url}")

        if content.error:
            logger.error(f"Content has error: {content.error}")
            return JobParseResponse(
                job=self._create_empty_job(content.url),
                confidence=0.0,
                warnings=[content.error],
            )

        soup = BeautifulSoup(content.html, "html.parser")

        logger.debug(f"Checking for JSON-LD structured data")
        job_data = self._extract_jsonld(soup)
        if job_data:
            logger.info(f"Successfully extracted from JSON-LD with confidence 0.95")
            return JobParseResponse(
                job=job_data,
                confidence=0.95,
                warnings=self.warnings,
            )

        logger.debug("No JSON-LD found, falling back to heuristic extraction")

        title = self._extract_title(soup, content.title)
        company = self._extract_company(soup, content.url)
        location = self._extract_location(soup)
        description = self._extract_description(soup, content.text)
        requirements = self._extract_list_section(soup, description, self.REQUIREMENT_PATTERNS)
        nice_to_have = self._extract_list_section(soup, description, self.NICE_TO_HAVE_PATTERNS)
        responsibilities = self._extract_list_section(
            soup, description, self.RESPONSIBILITY_PATTERNS
        )
        skills = self._extract_skills(description)
        job_type, remote = self._extract_job_type(soup, description)

        confidence = self._calculate_confidence(title, company, description)

        logger.info(f"Heuristic extraction complete:")
        logger.info(f"  - Title: {title}")
        logger.info(f"  - Company: {company}")
        logger.info(f"  - Location: {location}")
        logger.info(f"  - Description length: {len(description):,} chars")
        logger.info(f"  - Requirements: {len(requirements)} items")
        logger.info(f"  - Nice-to-have: {len(nice_to_have)} items")
        logger.info(f"  - Responsibilities: {len(responsibilities)} items")
        logger.info(f"  - Skills: {len(skills)} items")
        logger.info(f"  - Confidence: {confidence:.2%}")

        job = JobDescription(
            id=str(uuid.uuid4()),
            url=content.url,
            title=title,
            company=company,
            location=location,
            job_type=job_type,
            remote=remote,
            description=description,
            requirements=requirements,
            nice_to_have=nice_to_have,
            responsibilities=responsibilities,
            keywords=self._extract_keywords(description),
            skills_required=skills,
            raw_html=content.html,
            scraped_at=datetime.now(),
        )

        return JobParseResponse(
            job=job,
            confidence=confidence,
            warnings=self.warnings,
        )

    def _extract_jsonld(self, soup: BeautifulSoup) -> Optional[JobDescription]:
        """Extract job data from JSON-LD structured data."""
        scripts = soup.find_all("script", type="application/ld+json")
        logger.debug(f"Found {len(scripts)} JSON-LD script tags")

        for i, script in enumerate(scripts):
            try:
                script_content = script.string
                if script_content is None:
                    logger.debug(f"JSON-LD script {i} has no content")
                    continue

                data = json.loads(script_content)

                if isinstance(data, list):
                    for item in data:
                        if item.get("@type") == "JobPosting":
                            data = item
                            break
                    else:
                        continue

                if data.get("@type") == "JobPosting":
                    logger.info(f"Found JobPosting in JSON-LD script {i}")
                    org = data.get("hiringOrganization", {})
                    company = org.get("name", "") if isinstance(org, dict) else str(org)

                    loc = data.get("jobLocation", {})
                    if isinstance(loc, dict):
                        address = loc.get("address", {})
                        if isinstance(address, dict):
                            location = f"{address.get('addressLocality', '')}, {address.get('addressRegion', '')}".strip(
                                ", "
                            )
                        else:
                            location = str(address)
                    elif isinstance(loc, list) and loc:
                        location = str(loc[0])
                    else:
                        location = str(loc) if loc else None

                    description = data.get("description", "")
                    if description:
                        description = BeautifulSoup(description, "html.parser").get_text(
                            separator=" "
                        )

                    return JobDescription(
                        id=str(uuid.uuid4()),
                        url=data.get("url", ""),
                        title=data.get("title", ""),
                        company=company,
                        location=location,
                        description=description,
                        salary_range=self._parse_salary(data.get("baseSalary")),
                        job_type=data.get("employmentType"),
                        scraped_at=datetime.now(),
                    )

            except (json.JSONDecodeError, KeyError, TypeError) as e:
                logger.debug(f"Error parsing JSON-LD script {i}: {e}")
                continue

        return None

    def _parse_salary(self, salary_data) -> Optional[str]:
        """Parse salary from JSON-LD format."""
        if not salary_data:
            return None

        if isinstance(salary_data, dict):
            value = salary_data.get("value", {})
            if isinstance(value, dict):
                min_val = value.get("minValue")
                max_val = value.get("maxValue")
                currency = salary_data.get("currency", "USD")
                if min_val and max_val:
                    return f"{currency} {min_val:,} - {max_val:,}"
                elif min_val:
                    return f"{currency} {min_val:,}+"
            elif value:
                return str(value)

        return str(salary_data) if salary_data else None

    def _extract_title(self, soup: BeautifulSoup, page_title: Optional[str]) -> str:
        """Extract job title from the page."""
        for selector in self.TITLE_SELECTORS:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                text = element.get_text(strip=True)
                # Skip if it looks like a company name or navigation
                if len(text) < 100 and not any(x in text.lower() for x in ["menu", "nav", "sign"]):
                    return text

        # Fall back to page title, cleaning up common suffixes
        if page_title:
            # Remove common suffixes like " - Company Name | Careers"
            cleaned = re.split(r"\s*[-|]\s*", page_title)[0].strip()
            if cleaned:
                return cleaned

        self.warnings.append("Could not extract job title")
        return "Unknown Position"

    def _extract_company(self, soup: BeautifulSoup, url: str = "") -> str:
        """Extract company name from the page."""
        logger.debug("Extracting company name using CSS selectors")
        for selector in self.COMPANY_SELECTORS:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                company = element.get_text(strip=True)
                logger.debug(f"Found company via selector '{selector}': {company}")
                return company

        logger.debug("No company found via CSS selectors, checking meta tags")
        for meta in soup.find_all("meta"):
            if meta.get("property") in ["og:site_name", "twitter:site"]:
                if meta.get("content"):
                    company = meta["content"]
                    logger.debug(f"Found company via meta tag: {company}")
                    return company

        logger.debug("Trying to extract company from URL")
        if url:
            try:
                from urllib.parse import urlparse

                parsed = urlparse(url)
                hostname = parsed.netloc
                if hostname:
                    domain_parts = (
                        hostname.replace(".com", "")
                        .replace(".io", "")
                        .replace(".net", "")
                        .replace(".org", "")
                        .split(".")
                    )
                    for part in reversed(domain_parts):
                        if (
                            part
                            and len(part) > 2
                            and part not in ["www", "boards", "job", "careers", "jobs", "Hiring"]
                        ):
                            company = part.replace("-", " ").title()
                            logger.debug(f"Extracted company from URL: {company}")
                            return company
            except Exception as e:
                logger.debug(f"Could not extract company from URL: {e}")

        logger.warning("Could not extract company name")
        self.warnings.append("Could not extract company name")
        return "Unknown Company"

    def _extract_location(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract job location from the page."""
        for selector in self.LOCATION_SELECTORS:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                text = element.get_text(strip=True)
                # Basic validation - should look like a location
                if len(text) < 100:
                    return text

        return None

    def _extract_description(self, soup: BeautifulSoup, text_content: Optional[str]) -> str:
        """Extract the main job description."""
        # Try common description containers
        for selector in self.DESCRIPTION_SELECTORS:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(separator="\n", strip=True)
                if len(text) > 200:  # Should be substantial
                    return text

        # Fall back to extracted text content
        if text_content and len(text_content) > 200:
            return text_content

        # Last resort: get all paragraph text
        paragraphs = soup.find_all("p")
        text = "\n".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))

        if not text:
            self.warnings.append("Could not extract job description")
            return ""

        return text

    def _extract_list_section(
        self,
        soup: BeautifulSoup,
        description: str,
        patterns: list[str],
    ) -> list[str]:
        """Extract a list section (requirements, responsibilities, etc.)."""
        items = []

        # Find headers matching patterns
        for pattern in patterns:
            regex = re.compile(pattern, re.IGNORECASE)

            # Look for headers (h2, h3, h4, strong, b, or div/p with specific classes)
            for header in soup.find_all(["h2", "h3", "h4", "h5", "strong", "b"]):
                if regex.search(header.get_text()):
                    # Find the next list or content
                    next_elem = header.find_next_sibling()
                    section_text = []
                    while next_elem and next_elem.name not in ["h2", "h3", "h4", "h5"]:
                        if next_elem.name in ["ul", "ol"]:
                            for li in next_elem.find_all("li"):
                                text = li.get_text(strip=True)
                                if text and text not in items:
                                    items.append(text)
                            break
                        elif next_elem.name == "div" and not next_elem.find_parent("ul"):
                            div_text = next_elem.get_text(strip=True)
                            if div_text:
                                section_text.append(div_text)
                        next_elem = next_elem.find_next_sibling()

                    # If we found text in divs, try to parse bullets
                    if section_text and not items:
                        combined = " ".join(section_text)
                        bullet_items = re.split(r"[\n\r]+", combined)
                        for item in bullet_items:
                            item = item.strip()
                            if len(item) > 10:
                                items.append(item)

        # If no structured list found, try to extract from description text
        if not items and description:
            lines = description.split("\n")
            in_section = False

            for line in lines:
                line = line.strip()
                for pattern in patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        in_section = True
                        break

                if in_section and any(
                    re.search(p, line, re.IGNORECASE)
                    for p in self.REQUIREMENT_PATTERNS
                    + self.NICE_TO_HAVE_PATTERNS
                    + self.RESPONSIBILITY_PATTERNS
                    if p not in patterns
                ):
                    in_section = False

                if in_section:
                    if re.match(r"^[\-\•\*\>]\s*", line):
                        item = re.sub(r"^[\-\•\*\>]\s*", "", line)
                        if item and len(item) > 10 and item not in items:
                            items.append(item)
                    elif re.match(r"^\d+[\.\)]\s*", line):
                        item = re.sub(r"^\d+[\.\)]\s*", "", line)
                        if item and len(item) > 10 and item not in items:
                            items.append(item)

        return items[:20]  # Limit to avoid noise

    def _extract_skills(self, description: str) -> list[str]:
        """Extract technical skills from the description."""
        description_lower = description.lower()
        found_skills = []

        for skill in self.TECH_SKILLS:
            # Use word boundaries for matching
            pattern = r"\b" + re.escape(skill) + r"\b"
            if re.search(pattern, description_lower):
                # Use proper casing
                found_skills.append(skill.title() if skill.islower() else skill.upper())

        return list(set(found_skills))

    def _extract_keywords(self, description: str) -> list[str]:
        """Extract general keywords from the description."""
        # Common job-related keywords
        keywords = []
        keyword_patterns = [
            r"agile",
            r"scrum",
            r"lean",
            r"devops",
            r"ci/cd",
            r"remote",
            r"hybrid",
            r"on-?site",
            r"leadership",
            r"management",
            r"senior",
            r"junior",
            r"lead",
            r"startup",
            r"enterprise",
            r"b2b",
            r"b2c",
            r"saas",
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

    def _extract_job_type(
        self, soup: BeautifulSoup, description: str
    ) -> tuple[Optional[str], Optional[str]]:
        """Extract job type and remote status."""
        text = description.lower()

        # Job type
        job_type = None
        if "full-time" in text or "full time" in text:
            job_type = "full-time"
        elif "part-time" in text or "part time" in text:
            job_type = "part-time"
        elif "contract" in text:
            job_type = "contract"
        elif "internship" in text or "intern" in text:
            job_type = "internship"

        # Remote status
        remote = None
        if "remote" in text:
            if "hybrid" in text:
                remote = "hybrid"
            elif "no remote" in text or "not remote" in text:
                remote = "on-site"
            else:
                remote = "remote"
        elif "hybrid" in text:
            remote = "hybrid"
        elif "on-site" in text or "onsite" in text or "in-office" in text:
            remote = "on-site"

        return job_type, remote

    def _calculate_confidence(self, title: str, company: str, description: str) -> float:
        """Calculate confidence score for the extraction."""
        score = 0.0

        if title and title != "Unknown Position":
            score += 0.3
        if company and company != "Unknown Company":
            score += 0.2
        if description and len(description) > 200:
            score += 0.3
        if description and len(description) > 500:
            score += 0.2

        return min(score, 1.0)

    def _create_empty_job(self, url: str) -> JobDescription:
        """Create an empty job description for error cases."""
        return JobDescription(
            id=str(uuid.uuid4()),
            url=url,
            title="Unknown Position",
            company="Unknown Company",
            description="",
            scraped_at=datetime.now(),
        )
