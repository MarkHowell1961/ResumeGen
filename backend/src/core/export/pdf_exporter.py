import tempfile
from pathlib import Path
from typing import Optional

from ...models import Resume
from ...templates import get_template

# WeasyPrint requires GTK/Cairo libraries on Windows
# Try to import and provide helpful error if not available
WEASYPRINT_AVAILABLE = False
WEASYPRINT_ERROR = None

try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except OSError as e:
    WEASYPRINT_ERROR = (
        "WeasyPrint requires GTK libraries. On Windows, install GTK3 runtime from: "
        "https://github.com/nicholashaydensmith/gtk3-runtime or use MSYS2. "
        f"Original error: {e}"
    )
except ImportError as e:
    WEASYPRINT_ERROR = f"WeasyPrint not installed: {e}"


class PDFExportError(Exception):
    """Error during PDF export."""
    pass


class PDFExporter:
    """Export resumes to PDF using WeasyPrint."""

    def __init__(self, template_id: str = "ats_classic"):
        """Initialize with a template.

        Args:
            template_id: The template to use for rendering
        """
        self.template_id = template_id

    def _check_available(self):
        """Check if WeasyPrint is available."""
        if not WEASYPRINT_AVAILABLE:
            raise PDFExportError(WEASYPRINT_ERROR)

    def export(self, resume: Resume, output_path: Optional[Path] = None) -> Path:
        """Export a resume to PDF.

        Args:
            resume: The resume to export
            output_path: Optional path for the PDF. If not provided,
                        a temporary file is created.

        Returns:
            Path to the generated PDF file

        Raises:
            PDFExportError: If WeasyPrint is not available
        """
        self._check_available()

        # Get template and render HTML
        template = get_template(self.template_id)
        html_content = template.render_html(resume)

        # Create output path if not provided
        if output_path is None:
            fd, temp_path = tempfile.mkstemp(suffix=".pdf")
            output_path = Path(temp_path)

        # Convert HTML to PDF
        html = HTML(string=html_content)
        html.write_pdf(output_path)

        return output_path

    def export_bytes(self, resume: Resume) -> bytes:
        """Export a resume to PDF and return as bytes.

        Args:
            resume: The resume to export

        Returns:
            PDF file contents as bytes

        Raises:
            PDFExportError: If WeasyPrint is not available
        """
        self._check_available()

        template = get_template(self.template_id)
        html_content = template.render_html(resume)

        html = HTML(string=html_content)
        return html.write_pdf()


def is_pdf_export_available() -> bool:
    """Check if PDF export is available.

    Returns:
        True if WeasyPrint is properly configured
    """
    return WEASYPRINT_AVAILABLE


def get_pdf_export_error() -> Optional[str]:
    """Get the PDF export error message if not available.

    Returns:
        Error message or None if available
    """
    return WEASYPRINT_ERROR


def export_resume_to_pdf(
    resume: Resume,
    template_id: str = "ats_classic",
    output_path: Optional[Path] = None,
) -> Path:
    """Convenience function to export a resume to PDF.

    Args:
        resume: The resume to export
        template_id: The template to use
        output_path: Optional output path

    Returns:
        Path to the generated PDF
    """
    exporter = PDFExporter(template_id)
    return exporter.export(resume, output_path)


def export_resume_to_pdf_bytes(
    resume: Resume,
    template_id: str = "ats_classic",
) -> bytes:
    """Convenience function to export a resume to PDF bytes.

    Args:
        resume: The resume to export
        template_id: The template to use

    Returns:
        PDF file contents as bytes
    """
    exporter = PDFExporter(template_id)
    return exporter.export_bytes(resume)
