"""
services/pdf_service.py
Reads the text out of a PDF file using the pypdf library.
Kept separate from the routes so document processing has one clear home.
"""
from pypdf import PdfReader

# Stop reading the PDF once we have this many characters. (Review issue #1, B5)
# The AI only uses the first 40,000 (MAX_TEXT_CHARACTERS in ai_service.py).
# This limit is a little higher on purpose, so ai_service can still tell that
# the document was longer and add its "first part of this document" note.
MAX_PDF_CHARACTERS = 50_000


class PdfTextError(Exception):
    """Raised when we cannot get usable text from a PDF. The message is safe to show to users."""


def extract_text(file_path):
    """Return the PDF's text (up to MAX_PDF_CHARACTERS) as one string, or raise PdfTextError."""
    try:
        reader = PdfReader(file_path)
        page_texts = []
        total_characters = 0
        for page in reader.pages:
            page_text = page.extract_text() or ""
            page_texts.append(page_text)
            total_characters += len(page_text)

            # We already have enough text: don't read the remaining pages
            if total_characters >= MAX_PDF_CHARACTERS:
                break
    except FileNotFoundError:
        raise PdfTextError("The PDF file could not be found on the server.")
    except Exception:
        raise PdfTextError("This PDF could not be read. It may be damaged or password-protected.")

    text = "\n".join(page_texts).strip()
    # The last page read may take us slightly over the limit, so trim exactly
    text = text[:MAX_PDF_CHARACTERS]

    if not text:
        raise PdfTextError("This PDF contains no readable text (it may be scanned images).")
    return text