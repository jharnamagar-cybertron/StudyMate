"""
utils/url_helpers.py
Safe "go back to the page you came from" redirects. (Review issue #1, B6)

Forms send a hidden "next" field with the current page, e.g. "/subjects/2".
We must only redirect to pages on OUR site. Otherwise an attacker could make
a link that sends users to a fake website after they click a button
(an "open redirect").
"""
from urllib.parse import urlparse

from flask import redirect, request, url_for


def safe_next_url(target):
    """
    Return the cleaned path if it is a page on our own site, otherwise None.

    Allowed:  "/subjects/2", "/materials?q=python"
    Blocked:  "https://evil.com", "//evil.com", "/\\evil.com", "/\t/evil.com"
    """
    if not target:
        return None

    # Browsers ignore tabs and newlines in URLs, and treat "\" like "/".
    # So "/\evil.com" or "/<tab>/evil.com" would become "//evil.com".
    cleaned = "".join(ch for ch in target if ch not in "\t\r\n").replace("\\", "/")

    parsed = urlparse(cleaned)
    if parsed.scheme or parsed.netloc:
        return None  # has "https:" or a host name: another website
    if not cleaned.startswith("/") or cleaned.startswith("//"):
        return None  # must be a normal path on our site

    return cleaned


def redirect_back(default_endpoint):
    """Redirect to the form's "next" page if it is safe, otherwise to default_endpoint."""
    next_page = safe_next_url(request.form.get("next", ""))
    if next_page:
        return redirect(next_page)
    return redirect(url_for(default_endpoint))