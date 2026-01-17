from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Type of reference document."""

    BRAG_DOC = "brag_doc"
    COVER_LETTER = "cover_letter"
    PROJECT_DESCRIPTION = "project_description"
    CERTIFICATION = "certification"
    RECOMMENDATION = "recommendation"
    OTHER = "other"


class ReferenceDocument(BaseModel):
    """Reference document for resume enhancement."""

    id: str
    name: str
    document_type: DocumentType = DocumentType.OTHER
    file_path: str | None = None  # Path to original file
    content: str  # Extracted text content
    summary: str | None = None  # LLM-generated summary
    keywords: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class DocumentUpload(BaseModel):
    """Schema for document upload."""

    name: str
    document_type: DocumentType = DocumentType.OTHER
    content: str | None = None  # For text paste
    # File upload handled separately via multipart


class DocumentSummary(BaseModel):
    """Brief document info for listing."""

    id: str
    name: str
    document_type: DocumentType
    keywords: list[str]
    created_at: datetime
