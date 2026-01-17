import uuid
from datetime import datetime
from typing import Annotated, List

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query

from ...models import DocumentType, ReferenceDocument
from ...storage.database import get_db
from ...storage.repositories.document_repo import DocumentRepository
from ...core.documents import extract_text_from_pdf_bytes, summarize_document, PDFExtractionError

router = APIRouter()


async def get_repo() -> DocumentRepository:
    """Get a document repository instance."""
    db = await get_db()
    return DocumentRepository(db)


@router.get("/", response_model=list[ReferenceDocument])
async def list_documents(
    doc_type: DocumentType | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """List all reference documents."""
    repo = await get_repo()
    return await repo.list_all(doc_type=doc_type, limit=limit, offset=offset)


@router.get("/{doc_id}", response_model=ReferenceDocument)
async def get_document(doc_id: str):
    """Get a document by ID."""
    repo = await get_repo()
    doc = await repo.get_by_id(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")
    return doc


@router.post("/", response_model=ReferenceDocument)
async def upload_document(
    file: Annotated[UploadFile | None, File()] = None,
    name: str = Form(...),
    doc_type: DocumentType = Form(DocumentType.OTHER),
    content: str | None = Form(None),
):
    """Upload a new document (PDF or text)."""
    doc_id = str(uuid.uuid4())
    extracted_content = ""
    summary = None

    if file and file.filename:
        filename = file.filename.lower()
        if filename.endswith(".pdf"):
            try:
                file_data = await file.read()
                extracted_content = extract_text_from_pdf_bytes(file_data, filename)
            except PDFExtractionError as e:
                raise HTTPException(status_code=400, detail=e.message)
        elif filename.endswith((".txt", ".md", ".text")):
            extracted_content = await file.read()
            if isinstance(extracted_content, bytes):
                extracted_content = extracted_content.decode("utf-8", errors="replace")
        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported file type. Only PDF, TXT, and MD files are supported.",
            )
    elif content:
        extracted_content = content

    if extracted_content:
        summary = summarize_document(extracted_content)

    doc = ReferenceDocument(
        id=doc_id,
        name=name,
        document_type=doc_type,
        content=extracted_content,
        summary=summary,
    )

    repo = await get_repo()
    return await repo.create(doc)


@router.put("/{doc_id}", response_model=ReferenceDocument)
async def update_document(
    doc_id: str,
    name: str | None = Query(None),
    summary: str | None = Query(None),
):
    """Update a document's metadata."""
    repo = await get_repo()

    existing = await repo.get_by_id(doc_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")

    return await repo.update(doc_id, name=name, summary=summary)


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    """Delete a document by ID."""
    repo = await get_repo()

    deleted = await repo.delete(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")

    return {"message": "Document deleted successfully"}


@router.get("/by-ids/", response_model=list[ReferenceDocument])
async def get_documents_by_ids(doc_ids: Annotated[list[str], Query()]):
    """Get multiple documents by their IDs."""
    if not doc_ids:
        return []

    if len(doc_ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 documents per request")

    repo = await get_repo()
    return await repo.list_by_ids(doc_ids)


@router.get("/count")
async def count_documents(doc_type: DocumentType | None = None):
    """Count documents, optionally filtered by type."""
    repo = await get_repo()
    count = await repo.count(doc_type=doc_type)
    return {"count": count}
