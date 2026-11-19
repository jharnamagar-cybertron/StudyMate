"""
services/pdf_service.py
Reads the text out of a PDF file using the pypdf library.
Kept separate from the routes so document processing has one clear home.
"""
from pypdf import PdfReader


class PdfTextError(Exception):
    """Raised when we cannot get usable text from a PDF. The message is safe to show to users."""


def extract_text(file_path):
    """Return all the text in the PDF as one string, or raise PdfTextError."""
    try:
        reader = PdfReader(file_path)
        page_texts = []
        for page in reader.pages:
            page_texts.append(page.extract_text() or "")
    except FileNotFoundError:
        raise PdfTextError("The PDF file could not be found on the server.")
    except Exception:
        raise PdfTextError("This PDF could not be read. It may be damaged or password-protected.")

    text = "\n".join(page_texts).strip()
    if not text:
        raise PdfTextError("This PDF contains no readable text (it may be scanned images).")
    return text