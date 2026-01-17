# ResumeGen

A desktop application for generating job-tailored resumes using LLM technology. Takes a master resume and job description URL, generates ATS-optimized resume variants for user selection and iterative refinement.

## Quick Start

### Prerequisites

Install the following before running the application:

| Requirement | Version | Download |
|-------------|---------|----------|
| **Python** | 3.12+ | https://www.python.org/downloads/ |
| **uv** | Latest | https://docs.astral.sh/uv/getting-started/installation/ |
| **Node.js** | 18+ | https://nodejs.org/ |
| **Rust** | Latest | https://rustup.rs/ |
| **GTK3** (Windows, optional) | Latest | https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases |

> **Note:** GTK3 is only required for PDF export on Windows. HTML and Markdown export work without it.

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/MarkHowell1961/ResumeGen.git
   cd ResumeGen
   ```

2. **Install backend dependencies**
   ```bash
   cd backend
   uv sync
   playwright install chromium
   ```

3. **Install frontend dependencies**
   ```bash
   cd frontend
   npm install
   ```

### Running the Application

**Important:** Start the backend server first, then launch the desktop app.

#### Step 1: Start the Backend
```bash
cd backend
uv run uvicorn src.main:app --reload --port 8765
```
The API server will start at `http://localhost:8765`

#### Step 2: Launch the Desktop App
In a new terminal:
```bash
cd frontend
npm run tauri dev
```
This builds and launches the Tauri desktop application.

### Optional: Environment Variables

Create a `.env` file in `backend/` for LLM API access:
```
OPENCODE_ZEN_API_KEY=your_key    # Optional - free models work without key
OPENROUTER_API_KEY=sk-or-...     # Optional - for OpenRouter provider
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              Tauri 2.0 + React Desktop App                  │
│  ┌──────────────┬────────────────────┬───────────────────┐  │
│  │   Resume     │    3-Option        │      Chat         │  │
│  │   Preview    │    Carousel        │      Panel        │  │
│  │   (Left)     │    (Center)        │     (Bottom)      │  │
│  └──────────────┴────────────────────┴───────────────────┘  │
│                          │                                   │
│                   REST API (localhost:8765)                  │
│                          ▼                                   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Python Backend (FastAPI)                  │  │
│  │  • LLM orchestration (OpenRouter/CLI providers)        │  │
│  │  • Job URL scraping (Playwright + BeautifulSoup)       │  │
│  │  • PDF generation (WeasyPrint)                         │  │
│  │  • Resume template engine (code-based)                 │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Desktop Framework | Tauri 2.0 |
| Frontend | React 19 + TypeScript + Vite 5.4 |
| Styling | Tailwind CSS 3.4 |
| State Management | Zustand |
| Backend | Python 3.12 + FastAPI |
| Package Manager | uv (Python), npm (JS) |
| Database | SQLite with aiosqlite (async) |
| PDF Generation | WeasyPrint |
| Web Scraping | Playwright + BeautifulSoup |
| LLM Integration | OpenAI SDK (OpenRouter, OpenCode Zen) + CLI wrappers |

## LLM-Powered Job Parsing (NEW)

ResumeGen uses LLM-powered job parsing with URL browsing capability:

### How It Works
1. Submit a job URL to `/api/jobs/llm-parse`
2. LLM (OpenCode Zen/MiniMax m2.1 or OpenRouter) visits and analyzes the page
3. Returns structured job data with confidence score and AI notes
4. Falls back to heuristic scraping if LLM fails

### Supported Providers

| Provider | Model | Cost | Status |
|----------|-------|------|--------|
| **OpenCode Zen** | MiniMax M2.1 (Free) | FREE | Recommended |
| OpenRouter | GPT-4o | Paid | Fallback |
| OpenCode CLI | MiniMax m2.1 Zen | FREE | Legacy |

**OpenCode Zen** is now the default provider. It uses MiniMax M2.1 (free during beta) which is excellent for analysis and extraction tasks. No API key required for free models!

### Example Usage
```bash
curl -X POST http://localhost:8765/api/jobs/llm-parse \
  -H "Content-Type: application/json" \
  -d '{"url": "https://job-boards.greenhouse.io/company/jobs/123"}'
```

### Response
```json
{
  "job": {
    "id": "uuid",
    "url": "https://...",
    "title": "Software Engineer",
    "company": "Company Name",
    "description": "...",
    "requirements": [...],
    "skills_required": ["Python", "React", ...]
  },
  "confidence": 0.95,
  "extraction_method": "llm-url-analysis",
  "ai_notes": "Successfully extracted all fields from job posting"
}
```

## Project Structure

```
ResumeGen/
├── backend/
│   ├── pyproject.toml
│   ├── data/                          # SQLite database location
│   │   └── resumegen.db
│   └── src/
│       ├── main.py                    # FastAPI entry point
│       ├── config.py                  # Configuration
│       ├── api/routes/                # HTTP endpoints
│       │   ├── resume.py              # ✅ Resume CRUD
│       │   ├── job.py                 # ✅ Job parsing & management
│       │   ├── llm.py                 # ✅ LLM provider endpoints
│       │   ├── template.py            # ✅ Template rendering
│       │   └── export.py              # ✅ PDF/Markdown export
│       ├── core/
│       │   ├── llm/                   # ✅ LLM abstraction layer
│       │   │   ├── base.py            # Abstract provider interface
│       │   │   ├── openrouter.py      # OpenRouter (OpenAI SDK)
│       │   │   ├── opencode.py        # OpenCode CLI wrapper
│       │   │   ├── claude_code.py     # Claude Code CLI wrapper
│       │   │   └── factory.py         # Provider factory
│       │   ├── scraper/               # ✅ Web scraping
│       │   │   ├── base.py            # Abstract scraper
│       │   │   ├── playwright_scraper.py  # Headless browser
│       │   │   ├── job_extractor.py   # Job data extraction
│       │   │   └── job_scraper.py     # High-level interface
│       │   ├── generator/             # ⏳ Resume generation engine
│       │   └── export/                # ✅ PDF/Markdown export
│       ├── templates/                 # ✅ Code-based resume templates
│       │   ├── base.py                # Abstract template class
│       │   └── ats_classic.py         # ATS-friendly template
│       ├── models/                    # ✅ Pydantic schemas
│       │   ├── resume.py
│       │   ├── job.py
│       │   ├── llm.py
│       │   ├── generation.py
│       │   └── document.py
│       └── storage/                   # ✅ Database layer
│           ├── database.py            # SQLite schema & connection
│           └── repositories/
│               ├── resume_repo.py     # Resume CRUD
│               └── job_repo.py        # Job CRUD + search
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── src/
│       ├── App.tsx                    # ✅ Main application
│       ├── components/
│       │   ├── layout/                # ✅ 3-panel layout
│       │   ├── resume/                # ✅ Resume preview (iframe)
│       │   ├── job/                   # ✅ Job input & preview
│       │   ├── carousel/              # ⏳ Variant selector
│       │   └── chat/                  # ⏳ Chat interface
│       ├── stores/                    # ✅ Zustand state
│       ├── services/                  # ✅ API client
│       └── types/                     # ✅ TypeScript types
└── src-tauri/                         # ✅ Tauri Rust backend
```

## What's Been Completed

### Phase 1: Foundation ✅
- [x] Python backend with uv package manager
- [x] Tauri + React + Vite frontend
- [x] Pydantic data models (Resume, Job, Document, Generation, LLM)
- [x] FastAPI with health check endpoint
- [x] 3-panel layout skeleton in React
- [x] SQLite database with full-text search for jobs

### Phase 2: Core Resume Management ✅
- [x] Resume CRUD API endpoints (`/api/resumes/`)
- [x] Resume repository with SQLite storage
- [x] Base template class for code-based templates
- [x] ATS Classic template implementation (print-optimized CSS)
- [x] Template rendering API (`/api/templates/`)
- [x] Resume preview component (iframe-based HTML rendering)

### Phase 3: Job Description Parsing ✅
- [x] Playwright-based scraper for JavaScript-heavy career pages
- [x] BeautifulSoup HTML parser with heuristic extraction
- [x] JSON-LD structured data extraction
- [x] Job data extractor (title, company, requirements, skills, keywords)
- [x] Job repository with full-text search
- [x] Job API endpoints (`/api/jobs/`)
- [x] Job URL input component
- [x] Parsed job preview UI with confidence indicator

### Phase 4: LLM Integration (Partial) ✅
- [x] Abstract `BaseLLMProvider` interface
- [x] OpenRouter provider (using OpenAI SDK)
- [x] OpenCode CLI wrapper
- [x] Claude Code CLI wrapper
- [x] Provider factory pattern
- [x] LLM provider/model selector UI
- [x] Provider availability detection
- [ ] **Resume generation prompts** - NOT IMPLEMENTED
- [ ] **3-variant generation orchestrator** - NOT IMPLEMENTED

## Remaining Tasks

### Phase 5: Resume Generation Engine ✅ COMPLETED
Location: `backend/src/core/generator/`

**Completed:**
1. ✅ `engine.py` - Generation orchestrator
   - Accept master resume + parsed job description
   - Generate prompts for LLM
   - Request 3 tailored resume variants
   - Parse LLM responses back to Resume models

2. ✅ `prompts.py` - Prompt templates
   - System prompt for resume tailoring
   - Instructions for ATS optimization
   - Variant differentiation (conservative, balanced, aggressive)

3. ✅ `/api/llm/generate` endpoint
   - Wire up generation engine
   - Return 3 `ResumeVariant` objects

4. ✅ `/api/llm/iterate` endpoint
   - Accept selected variant + user instruction
   - Apply incremental changes via LLM

### Phase 6: Variant Carousel UI ✅ COMPLETED
Location: `frontend/src/components/carousel/`

**Completed:**
1. ✅ `VariantCarousel.tsx`
   - Display 3 resume variants side-by-side as cards
   - Arrow key navigation between variants
   - Visual diff highlighting (highlights, match score)

2. ✅ `VariantCard.tsx`
   - Summary of changes from master resume
   - "Select" button to choose variant
   - Match score indicator

3. ✅ `App.tsx`
   - Added state for generated variants
   - Wired "Generate Resume Variants" button to API
   - Shows carousel after generation

### Phase 7: Chat Interface ✅ COMPLETED
Location: `frontend/src/components/chat/`

**Completed:**
1. ✅ Backend: Chat session management
   - Store messages in `chat_sessions` table
   - Context-aware prompts (include selected resume + job)

2. ✅ `ChatPanel.tsx`
   - Message history display
   - Input field with send button
   - Integration with LLM iterate endpoint

3. ✅ `ChatMessage.tsx`
   - User/assistant message styling
   - Timestamp display

4. ✅ `App.tsx`
   - Chat panel enabled after variant selection
   - Resume preview updates on chat refinements

### Phase 8: Export System ✅ COMPLETED
Location: `backend/src/core/export/` and `frontend/src/components/export/`

**Backend (Previously Completed):**
1. ✅ `pdf_exporter.py` - WeasyPrint PDF generation with graceful fallback
2. ✅ `markdown_exporter.py` - Full Markdown export with all resume sections
3. ✅ `/api/export/{resume_id}/pdf` endpoint
4. ✅ `/api/export/{resume_id}/markdown` endpoint
5. ✅ `/api/export/{resume_id}/html` endpoint
6. ✅ `/api/export/status` endpoint (checks PDF availability)

**Frontend (Newly Completed):**
1. ✅ `ExportMenu.tsx` - Dropdown with PDF/Markdown/HTML export options
2. ✅ Uses browser download (Tauri dialog ready for desktop build)
3. ✅ Integrated into resume preview panel

**Note:** PDF export requires GTK3 libraries on Windows. Install from:
https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer
Markdown and HTML export work without additional dependencies.

### Phase 9: Reference Documents ✅ COMPLETED
Location: `backend/src/core/documents/`

**Completed:**
1. ✅ Document upload API
   - PDF text extraction (pypdf/pdfplumber)
   - Store in `documents` table

2. ✅ Document management UI
   - Upload button
   - Document list with delete

3. ✅ Include documents in generation context
   - Pass document content to LLM prompts
   - "Brag doc" integration

### Phase 10: Polish & Packaging ✅ COMPLETED

**Completed:**
1. ✅ Unit tests for core modules (pytest) - 70 tests for models and templates
2. ✅ Integration tests for API endpoints - 16 tests covering all major endpoints
3. ✅ Error handling improvements - user-friendly messages, timeout handling, error boundary
4. ✅ Loading states and UX polish - already implemented with animated progress indicators

### Phase 11: Job Parsing Improvements ✅ COMPLETED

**Objective**: Improve LLM job analysis quality and fix UI issues

**Completed:**
- Backend:
  - ✅ Improved LLM prompt to focus on job-relevant content only (ignores nav/footer/About pages)
  - ✅ Added structured benefits extraction to JobDescription model (health, retirement, time_off, other)
  - ✅ Database migration for benefits field (ALTER TABLE with fallback)
  - ✅ Added job update API endpoint (PUT /api/jobs/{job_id})
  - ✅ Better error logging for 500 errors on generate (includes traceback)

- Frontend:
  - ✅ Fixed AI result scrolling (max-height container with overflow-y-auto)
  - ✅ Updated TypeScript types for structured benefits
  - ✅ Display structured benefits in LLMJobResult and JobPreview (with icons)
  - ✅ Added job list tab with search, edit, delete
  - ✅ Add edit job modal dialog
  - ✅ Add master resume clarification UI (in Reference Documents section)

**New Features:**
- Job List tab shows all saved jobs with search
- Edit button opens modal to modify job details
- Delete button removes jobs (with confirmation)
- Structured benefits display with icons (health, retirement, time off, other)
- Educational panel explains Master Resume vs Reference Documents

**Bug Fixes:**
- 500 errors now include full traceback for debugging
- AI result panel is now scrollable 

## Running the Application

### Backend
```bash
cd backend
uv sync                    # Install dependencies
uv run uvicorn src.main:app --reload --port 8765
```

### Frontend (Development)
```bash
cd frontend
npm install
npm run dev               # Vite dev server on :5173
```

### Frontend (Tauri Desktop)
```bash
cd frontend
npm run tauri dev         # Launches desktop app
```

## API Endpoints Summary

| Endpoint | Method | Status | Description |
|----------|--------|--------|-------------|
| `/health` | GET | ✅ | Health check |
| `/api/resumes/` | GET | ✅ | List resumes |
| `/api/resumes/master` | GET | ✅ | Get master resume |
| `/api/resumes/{id}` | GET/PUT/DELETE | ✅ | Resume CRUD |
| `/api/jobs/` | GET | ✅ | List jobs |
| `/api/jobs/parse` | POST | ✅ | Parse job from URL |
| `/api/jobs/llm-parse` | POST | ✅ | Parse job using LLM URL analysis |
| `/api/jobs/search` | GET | ✅ | Full-text search |
| `/api/jobs/{id}` | GET/PUT/DELETE | ✅ | Job CRUD |
| `/api/templates/` | GET | ✅ | List templates |
| `/api/templates/{id}/preview` | GET | ✅ | Preview template |
| `/api/templates/render/{id}` | GET | ✅ | Render resume HTML |
| `/api/llm/providers` | GET | ✅ | List LLM providers |
| `/api/llm/providers/{p}/models` | GET | ✅ | List models |
| `/api/llm/generate` | POST | ✅ | Generate variants |
| `/api/llm/iterate` | POST | ✅ | Refine variant |
| `/api/export/status` | GET | ✅ | Check export availability |
| `/api/export/{id}/pdf` | GET | ✅ | Export PDF (requires GTK) |
| `/api/export/{id}/markdown` | GET | ✅ | Export Markdown |
| `/api/export/{id}/html` | GET | ✅ | Export HTML |

## Features

### Resizable Resume Preview (NEW)
The resume preview panel is now resizable:
- **Drag the handle** between the preview and main content to resize
- Width persists across sessions (saved to localStorage)
- Range: 200px to 800px

## Key Data Models

### Resume
```python
class Resume(BaseModel):
    id: str
    name: str
    is_master: bool
    contact: ContactInfo
    summary: str | None
    experience: list[Experience]
    education: list[Education]
    skills: list[Skill]
    certifications: list[str]
    projects: list[Project]
    source_job_id: str | None
```

### JobDescription
```python
class JobDescription(BaseModel):
    id: str
    url: str
    title: str
    company: str
    location: str | None
    description: str
    requirements: list[str]
    nice_to_have: list[str]
    responsibilities: list[str]
    keywords: list[str]
    skills_required: list[str]
```

## Environment Variables

Create `.env` in `backend/`:
```
OPENCODE_ZEN_API_KEY=your_api_key_from_opencode_ai   # Optional - for OpenCode Zen (free models work without key)
OPENROUTER_API_KEY=sk-or-...                         # Optional - for OpenRouter provider
```

Free models on OpenCode Zen (MiniMax M2.1, Grok Code, GLM 4.7, Big Pickle, GPT-5 Nano) work without an API key. Paid models (Claude, GPT-5) require an API key from https://opencode.ai.

## Notes for Contributors

1. **Backend uses snake_case**, frontend has dual support (snake_case from API, camelCase aliases for convenience)

2. **LLM providers are abstracted** - implement `BaseLLMProvider` to add new providers

3. **Templates are code-based** - extend `BaseResumeTemplate` for new designs

4. **Database migrations** - Currently using `CREATE TABLE IF NOT EXISTS`. For schema changes, delete `data/resumegen.db` or add migration logic.

5. **Playwright requires browser install**: `playwright install chromium`
