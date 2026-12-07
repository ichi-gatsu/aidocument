import pytest
fitz = pytest.importorskip("fitz")
from core.pdf_processor import PDFProcessingError, extract_pdf_text

def make_pdf(*texts):
    doc = fitz.open()
    for text in texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data

def test_extracts_text_and_preserves_page_numbers():
    result = extract_pdf_text(make_pdf("First page", "Second page"))
    assert result.page_count == 2
    assert result.pages[0].page_number == 1
    assert "First page" in result.pages[0].text
    assert "Second page" in result.pages[1].text

def test_rejects_non_pdf():
    with pytest.raises(PDFProcessingError, match="not a valid PDF"):
        extract_pdf_text(b"not pdf")

def test_rejects_character_limit():
    with pytest.raises(PDFProcessingError, match="character limit"):
        extract_pdf_text(make_pdf("Long text"), max_document_chars=2)

def test_retains_blank_pages():
    result = extract_pdf_text(make_pdf("Some text", ""))
    assert result.page_count == 2
    assert result.pages[1].text == ""
