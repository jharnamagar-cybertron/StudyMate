"""
services/pdf_service.py
Reads PDF files with the pypdf library.
Kept separate from the routes so document processing has one clear home.

Two ways of giving a PDF to the AI:
  - prepare_for_ai(): (Phase 11, Step 2) the PDF ITSELF (first MAX_AI_PAGES pages),
    so Gemini can read equations, tables, diagrams and scanned pages.
  - extract_text(): the plain text only. Used as a fallback when the PDF is too
    big to attach (for example a scan with very large images).
"""
import io

from pypdf import PdfReader, PdfWriter

# Stop reading text once we have this many characters. (Review issue #1, B5)
# The AI only uses the first 40,000 (MAX_TEXT_CHARACTERS in ai_service.py).
# This limit is a little higher on purpose, so ai_service can still tell that
# the document was longer and add its "first part of this document" note.
MAX_PDF_CHARACTERS = 50_000

# Phase 11, Step 2: how much of the PDF itself is sent to the AI.
# Every page is processed like an image, which uses more of the free quota,
# so only the first MAX_AI_PAGES pages are sent.
MAX_AI_PAGES = 30
# Google documents up to 50 MB for a PDF attached directly to a request
# (and 100 MB per request in total, counted after base64 encoding).
# We use a much lower limit on purpose: smaller requests are faster and use less
# of the free quota. Bigger PDFs fall back to plain text. (Comment updated in Review 3.)
MAX_AI_PDF_BYTES = 15 * 1024 * 1024


class PdfTextError(Exception):
    """Raised when we cannot get usable content from a PDF. The message is safe to show to users."""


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


def prepare_for_ai(file_path):
    """
    Get a material ready to send to the AI. Returns a dictionary:
      {"pdf_bytes": the PDF to attach (or None),
       "text": the plain text (only used when pdf_bytes is None),
       "shortened": True if the document had more pages than we send}
    Raises PdfTextError if the PDF can't be read.
    """
    try:
        reader = PdfReader(file_path)
        total_pages = len(reader.pages)

        # Copy only the first MAX_AI_PAGES pages into a new, smaller PDF in memory
        writer = PdfWriter()
        for page in reader.pages[:MAX_AI_PAGES]:
            writer.add_page(page)
        buffer = io.BytesIO()
        writer.write(buffer)
        pdf_bytes = buffer.getvalue()
    except FileNotFoundError:
        raise PdfTextError("The PDF file could not be found on the server.")
    except Exception:
        raise PdfTextError("This PDF could not be read. It may be damaged or password-protected.")

    if total_pages == 0:
        raise PdfTextError("This PDF has no pages.")

    was_shortened = total_pages > MAX_AI_PAGES

    if len(pdf_bytes) <= MAX_AI_PDF_BYTES:
        return {"pdf_bytes": pdf_bytes, "text": None, "shortened": was_shortened}

    # Too big to attach (usually very large scanned images): use the text instead
    return {"pdf_bytes": None, "text": extract_text(file_path), "shortened": was_shortened}