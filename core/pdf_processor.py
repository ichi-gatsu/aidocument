from dataclasses import dataclass
import fitz
from config import MAX_DOCUMENT_CHARS, MAX_UPLOAD_SIZE_MB

class PDFProcessingError(ValueError):
    """Raised when a PDF cannot be safely processed."""

@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str

@dataclass(frozen=True)
class ExtractedDocument:
    pages: list[ExtractedPage]
    total_chars: int
    page_count: int

    @property
    def full_text(self) -> str:
        return "\n\n".join(f"[Page {p.page_number}]\n{p.text}" for p in self.pages)

def extract_pdf_text(file_bytes: bytes, *, max_upload_size_mb: int = MAX_UPLOAD_SIZE_MB,
                     max_document_chars: int = MAX_DOCUMENT_CHARS) -> ExtractedDocument:
    if not file_bytes:
        raise PDFProcessingError("The uploaded file is empty.")
    if len(file_bytes) > max_upload_size_mb * 1024 * 1024:
        raise PDFProcessingError(f"File is too large. Maximum allowed size is {max_upload_size_mb} MB.")
    if not file_bytes.startswith(b"%PDF-"):
        raise PDFProcessingError("The uploaded file is not a valid PDF.")
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFProcessingError("The PDF could not be opened or is corrupted.") from exc
    try:
        if doc.is_encrypted:
            raise PDFProcessingError("Password-protected PDFs are not supported.")
        pages, total_chars = [], 0
        for number, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            total_chars += len(text)
            if total_chars > max_document_chars:
                raise PDFProcessingError(
                    f"Document exceeds the {max_document_chars:,}-character limit. No text was truncated."
                )
            pages.append(ExtractedPage(number, text))
        if not pages:
            raise PDFProcessingError("The PDF contains no pages.")
        return ExtractedDocument(pages, total_chars, len(pages))
    finally:
        doc.close()
