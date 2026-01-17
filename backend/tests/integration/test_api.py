"""
Integration tests for API endpoints.

Uses FastAPI's TestClient to test endpoints without running a server.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from datetime import date
from uuid import uuid4

from src.main import app
from src.storage.database import init_db


@pytest.fixture
async def client():
    """Create async test client with initialized database."""
    # Initialize database for tests
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test health endpoint returns healthy status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "0.1.0"

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "ResumeGen API"
        assert "docs" in data


class TestResumeAPI:
    """Tests for resume API endpoints."""

    @pytest.fixture
    def sample_resume_data(self):
        """Sample resume creation data."""
        return {
            "name": "Test Resume",
            "is_master": False,
            "contact": {
                "name": "John Doe",
                "email": "john@example.com",
                "phone": "+1-555-1234",
                "location": "San Francisco, CA",
            },
            "summary": "Experienced software engineer",
            "experience": [
                {
                    "company": "Tech Corp",
                    "title": "Software Engineer",
                    "start_date": "2022-01-15",
                    "end_date": None,
                    "description": "Building great software",
                    "achievements": ["Led team of 5", "Increased performance by 50%"],
                }
            ],
            "education": [
                {
                    "institution": "MIT",
                    "degree": "Bachelor of Science",
                    "field": "Computer Science",
                    "graduation_date": "2020-05-15",
                    "gpa": 3.8,
                }
            ],
            "skills": [
                {"name": "Python", "category": "technical", "proficiency": "expert"},
                {"name": "JavaScript", "category": "technical"},
            ],
            "certifications": ["AWS Solutions Architect"],
            "projects": [
                {
                    "name": "Portfolio",
                    "description": "Personal website",
                    "technologies": ["React", "Node.js"],
                }
            ],
        }

    @pytest.mark.asyncio
    async def test_list_resumes_empty(self, client):
        """Test listing resumes when none exist."""
        response = await client.get("/api/resumes/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_create_resume(self, client, sample_resume_data):
        """Test creating a new resume."""
        response = await client.post("/api/resumes/", json=sample_resume_data)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Resume"
        assert "id" in data
        assert data["contact"]["name"] == "John Doe"
        assert len(data["experience"]) == 1
        assert len(data["skills"]) == 2

    @pytest.mark.asyncio
    async def test_get_resume_by_id(self, client, sample_resume_data):
        """Test retrieving a resume by ID."""
        # Create a resume first
        create_response = await client.post("/api/resumes/", json=sample_resume_data)
        resume_id = create_response.json()["id"]

        # Get by ID
        response = await client.get(f"/api/resumes/{resume_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == resume_id
        assert data["name"] == "Test Resume"

    @pytest.mark.asyncio
    async def test_get_resume_not_found(self, client):
        """Test 404 for non-existent resume."""
        response = await client.get(f"/api/resumes/{uuid4()}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_resume(self, client, sample_resume_data):
        """Test updating a resume."""
        # Create a resume first
        create_response = await client.post("/api/resumes/", json=sample_resume_data)
        resume_id = create_response.json()["id"]

        # Update it
        update_data = {"name": "Updated Resume", "summary": "New summary"}
        response = await client.put(f"/api/resumes/{resume_id}", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Resume"
        assert data["summary"] == "New summary"

    @pytest.mark.asyncio
    async def test_delete_resume(self, client, sample_resume_data):
        """Test deleting a resume."""
        # Create a resume first
        create_response = await client.post("/api/resumes/", json=sample_resume_data)
        resume_id = create_response.json()["id"]

        # Delete it
        response = await client.delete(f"/api/resumes/{resume_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_response = await client.get(f"/api/resumes/{resume_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_master_resume(self, client, sample_resume_data):
        """Test creating a master resume."""
        sample_resume_data["is_master"] = True
        response = await client.post("/api/resumes/", json=sample_resume_data)
        assert response.status_code == 201
        data = response.json()
        assert data["is_master"] is True

    @pytest.mark.asyncio
    async def test_get_master_resume(self, client, sample_resume_data):
        """Test getting the master resume."""
        # Create a master resume
        sample_resume_data["is_master"] = True
        await client.post("/api/resumes/", json=sample_resume_data)

        # Get master
        response = await client.get("/api/resumes/master")
        assert response.status_code == 200
        data = response.json()
        assert data["is_master"] is True

    @pytest.mark.asyncio
    async def test_duplicate_resume(self, client, sample_resume_data):
        """Test duplicating a resume."""
        # Create original
        create_response = await client.post("/api/resumes/", json=sample_resume_data)
        resume_id = create_response.json()["id"]

        # Duplicate it
        response = await client.post(
            f"/api/resumes/{resume_id}/duplicate?new_name=Duplicated%20Resume"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Duplicated Resume"
        assert data["id"] != resume_id
        assert data["is_master"] is False


class TestTemplateAPI:
    """Tests for template API endpoints."""

    @pytest.mark.asyncio
    async def test_list_templates(self, client):
        """Test listing available templates."""
        response = await client.get("/api/templates/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1  # At least ATS Classic exists

    @pytest.mark.asyncio
    async def test_get_template_preview(self, client):
        """Test getting template preview returns HTML."""
        response = await client.get("/api/templates/ats_classic/preview")
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
        # Verify it's actual HTML
        assert "<!DOCTYPE html>" in response.text
        assert "Jane Smith" in response.text  # Sample data name


class TestExportAPI:
    """Tests for export API endpoints."""

    @pytest.mark.asyncio
    async def test_export_status(self, client):
        """Test export status endpoint."""
        response = await client.get("/api/export/status")
        assert response.status_code == 200
        data = response.json()
        assert "pdf_available" in data
        assert "markdown_available" in data
        assert "html_available" in data


class TestLLMAPI:
    """Tests for LLM API endpoints."""

    @pytest.mark.asyncio
    async def test_list_providers(self, client):
        """Test listing LLM providers."""
        response = await client.get("/api/llm/providers")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestJobAPI:
    """Tests for job API endpoints."""

    @pytest.fixture
    def sample_manual_job(self):
        """Sample manual job input."""
        return {
            "title": "Software Engineer",
            "company": "Tech Corp",
            "description": "Build great software using Python and React.",
            "location": "San Francisco",
            "requirements": ["5+ years Python", "React experience"],
        }

    @pytest.mark.asyncio
    async def test_list_jobs_empty(self, client):
        """Test listing jobs when none exist."""
        response = await client.get("/api/jobs/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
