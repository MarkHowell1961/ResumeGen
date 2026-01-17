import io
from pathlib import Path
from typing import Optional

from pypdf import PdfReader


class PDFExtractionError(Exception):
    """Error extracting text from PDF."""

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


def extract_text_from_pdf(file_path: str | Path) -> str:
    """Extract text content from a PDF file.

    Args:
        file_path: Path to the PDF file

    Returns:
        Extracted text content

    Raises:
        PDFExtractionError: If extraction fails
    """
    try:
        path = Path(file_path)
        if not path.exists():
            raise PDFExtractionError(f"File not found: {file_path}")

        if path.stat().st_size == 0:
            raise PDFExtractionError(f"File is empty: {file_path}")

        with open(path, "rb") as f:
            reader = PdfReader(f)

        full_text = []

        for page_num, page in enumerate(reader.pages):
            try:
                text = page.extract_text()
                if text:
                    full_text.append(text)
            except Exception as e:
                continue

        extracted = "\n\n".join(full_text)

        if not extracted:
            extracted = _extract_from_images_fallback(reader)

        return extracted.strip()

    except PDFExtractionError:
        raise
    except Exception as e:
        raise PDFExtractionError(
            f"Failed to extract text from PDF: {e}",
            {"file_path": str(file_path)},
        )


def extract_text_from_pdf_bytes(data: bytes, filename: str = "uploaded.pdf") -> str:
    """Extract text from PDF data in memory.

    Args:
        data: PDF file bytes
        filename: Original filename for error messages

    Returns:
        Extracted text content

    Raises:
        PDFExtractionError: If extraction fails
    """
    try:
        if not data:
            raise PDFExtractionError("Empty PDF data")

        reader = PdfReader(io.BytesIO(data))

        full_text = []

        for page_num, page in enumerate(reader.pages):
            try:
                text = page.extract_text()
                if text:
                    full_text.append(text)
            except Exception as e:
                continue

        extracted = "\n\n".join(full_text)

        if not extracted:
            extracted = _extract_from_images_fallback(reader)

        return extracted.strip()

    except PDFExtractionError:
        raise
    except Exception as e:
        raise PDFExtractionError(
            f"Failed to extract text from PDF: {e}",
            {"filename": filename},
        )


def _extract_from_images_fallback(reader: PdfReader) -> str:
    """Try to extract text from embedded images (OCR fallback).

    This is a simplified fallback. For full OCR support, would need
    pytesseract or similar. Returns empty string if no text found.
    """
    try:
        for page in reader.pages:
            if "/XObject" in page["/Resources"]:
                xObject = page["/Resources"]["/XObject"]
                for obj in xObject.values():
                    if obj["/Subtype"] == "/Image":
                        return ""
        return ""
    except Exception:
        return ""


def summarize_document(content: str, max_length: int = 500) -> str:
    """Create a brief summary of document content.

    For now, this extracts the first few paragraphs.
    A more sophisticated version could use LLM for summarization.

    Args:
        content: Full document content
        max_length: Maximum summary length

    Returns:
        Brief summary of the document
    """
    if not content:
        return ""

    paragraphs = content.split("\n\n")
    summary_parts = []

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(para) > 200:
            para = para[:200] + "..."
        summary_parts.append(para)

    summary = "\n\n".join(summary_parts[:3])

    if len(summary) > max_length:
        summary = summary[:max_length] + "..."

    return summary
