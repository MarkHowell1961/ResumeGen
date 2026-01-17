from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, PlainTextResponse, HTMLResponse

from ...storage.database import get_db
from ...storage.repositories.resume_repo import ResumeRepository
from ...templates import get_template, list_templates as get_all_templates
from ...core.export import (
    export_resume_to_pdf_bytes,
    export_resume_to_markdown,
    is_pdf_export_available,
    get_pdf_export_error,
    PDFExportError,
)

router = APIRouter()


async def get_repo() -> ResumeRepository:
    """Get a resume repository instance."""
    db = await get_db()
    return ResumeRepository(db)


@router.get("/status")
async def export_status():
    """Check export capabilities status.

    Returns info about what export formats are available.
    """
    return {
        "pdf_available": is_pdf_export_available(),
        "pdf_error": get_pdf_export_error(),
        "markdown_available": True,
        "html_available": True,
    }


@router.get("/{resume_id}/pdf")
async def export_pdf(resume_id: str, template: str = "ats_classic"):
    """Export a resume as PDF.

    Args:
        resume_id: The resume ID to export
        template: Template ID to use for rendering

    Returns:
        PDF file as binary response
    """
    if not is_pdf_export_available():
        raise HTTPException(
            status_code=503,
            detail=get_pdf_export_error() or "PDF export not available",
        )

    repo = await get_repo()
    resume = await repo.get_by_id(resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        pdf_bytes = export_resume_to_pdf_bytes(resume, template_id=template)

        # Generate filename from resume name
        filename = f"{resume.name.replace(' ', '_')}_resume.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            },
        )
    except PDFExportError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.get("/{resume_id}/markdown", response_class=PlainTextResponse)
async def export_markdown(resume_id: str):
    """Export a resume as Markdown.

    Args:
        resume_id: The resume ID to export

    Returns:
        Markdown formatted text
    """
    repo = await get_repo()
    resume = await repo.get_by_id(resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        markdown = export_resume_to_markdown(resume)
        return PlainTextResponse(
            content=markdown,
            headers={
                "Content-Disposition": f'attachment; filename="{resume.name.replace(" ", "_")}_resume.md"'
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Markdown generation failed: {str(e)}")


@router.get("/{resume_id}/html", response_class=HTMLResponse)
async def export_html(resume_id: str, template: str = "ats_classic"):
    """Export a resume as HTML.

    Args:
        resume_id: The resume ID to export
        template: Template ID to use for rendering

    Returns:
        HTML document
    """
    repo = await get_repo()
    resume = await repo.get_by_id(resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    try:
        tmpl = get_template(template)
        html = tmpl.render_html(resume)
        return HTMLResponse(content=html)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/templates")
async def list_templates():
    """List available resume templates."""
    return get_all_templates()
