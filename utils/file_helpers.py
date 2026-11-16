"""
utils/file_helpers.py
Helpers for handling uploaded files safely.
"""
import os
import uuid

# Every real PDF file begins with these 5 bytes
PDF_SIGNATURE = b"%PDF-"


def has_pdf_extension(filename):
    """Return True if the filename ends with .pdf (any capitalisation)."""
    return filename.lower().endswith(".pdf")


def looks_like_pdf(uploaded_file):
    """
    Return True if the file's content really starts like a PDF.
    This catches files that were simply renamed, e.g. virus.exe -> notes.pdf.
    """
    first_bytes = uploaded_file.stream.read(len(PDF_SIGNATURE))
    uploaded_file.stream.seek(0)  # go back to the start so the file can be saved
    return first_bytes == PDF_SIGNATURE


def make_stored_filename():
    """Create a random, unique filename for saving on disk, e.g. '3f9a...e2.pdf'."""
    return uuid.uuid4().hex + ".pdf"


def clean_original_filename(filename):
    """Keep only the file's name (no folder path) and limit its length for the database."""
    name = os.path.basename(filename.replace("\\", "/")).strip()
    return name[:255] or "document.pdf"