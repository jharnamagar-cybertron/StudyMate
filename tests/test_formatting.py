"""
tests/test_formatting.py
Tests for services/formatting.py (Phase 11): AI text becomes SAFE HTML.
These tests don't need the database.
"""
from services.formatting import format_ai_text


def test_dangerous_html_is_removed():
    """Scripts, images with onerror, and javascript: links must never reach the page."""
    ai_text = (
        "Hello <script>alert(1)</script> "
        "<img src=x onerror=alert(2)> "
        "[click me](javascript:alert(3))"
    )
    html = str(format_ai_text(ai_text))
    assert "<script" not in html
    assert "<img" not in html
    assert "onerror" not in html
    assert "javascript:" not in html
    assert "alert" not in html


def test_markdown_bold_and_table():
    """Bold text and Markdown tables become real HTML."""
    html = str(format_ai_text("**Key idea**\n\n| n | x |\n|---|---|\n| 1 | 2.5 |"))
    assert "<strong>Key idea</strong>" in html
    assert "<table>" in html
    assert "<td>2.5</td>" in html


def test_maths_is_kept_exactly():
    """Underscores in maths must not become italics, and the formula must stay intact."""
    html = str(format_ai_text("Newton-Raphson: $x_{n+1} = x_n - f(x_n)$"))
    assert r"\(x_{n+1} = x_n - f(x_n)\)" in html
    assert "<em>" not in html


def test_html_inside_maths_is_escaped():
    """Even inside maths, < and > are escaped, so maths can't be used to sneak in HTML."""
    html = str(format_ai_text("$a < b$ and $$<script>x</script>$$"))
    assert "&lt;" in html
    assert "<script" not in html


def test_chemistry_is_kept_for_mhchem():
    """Step 1b: \\ce{...} chemistry passes through intact (the arrow's > is safely escaped)."""
    html = str(format_ai_text(r"$$\ce{6CO2 + 6H2O -> C6H12O6 + 6O2}$$"))
    assert r"\[\ce{6CO2 + 6H2O -&gt; C6H12O6 + 6O2}\]" in html