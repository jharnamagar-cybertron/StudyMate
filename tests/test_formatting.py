"""
tests/test_formatting.py
Tests for services/formatting.py (Phase 11): AI text becomes SAFE HTML.
These tests don't need the database.
"""
from services.formatting import format_ai_text


def test_dangerous_html_is_removed():
    """
    Scripts, images with onerror, and javascript: links must never become real HTML.
    Since Review 3 (N5) any HTML the AI writes is shown as harmless TEXT
    (&lt;script&gt;), so we check that no real tag or attribute exists.
    """
    ai_text = (
        "Hello <script>alert(1)</script> "
        "<img src=x onerror=alert(2)> "
        "[click me](javascript:alert(3))"
    )
    html = str(format_ai_text(ai_text))

    # No real tags: every < from the AI was turned into &lt;
    assert "<script" not in html
    assert "<img" not in html
    assert "<a " not in html and "<a>" not in html

    # No real attributes: these only exist inside a real tag (<img onerror=...>)
    assert " onerror=alert" not in html.replace("&lt;img src=x onerror=alert", "")
    assert "href=" not in html

    # The attack is shown to the student as plain text instead
    assert "&lt;script&gt;" in html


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


# ---------------- Review 3 ----------------

def test_tag_names_are_shown_as_text():
    """N5: an answer that mentions <title> must show it, and the rest must not break."""
    html = str(format_ai_text("Use the <title> tag in the head.\n\nNext paragraph."))
    assert "&lt;title&gt;" in html
    assert "<p>Next paragraph.</p>" in html
    assert "&lt;/p&gt;" not in html          # no broken HTML shown to the student


def test_less_than_comparison_keeps_its_text():
    """N5: 'x<y' must not swallow the text after it."""
    html = str(format_ai_text("If x<y and y>z then stop."))
    assert "x&lt;y and y&gt;z then stop." in html


def test_dollar_signs_in_code_block_are_not_maths():
    """N6: PHP code with $ variables stays exactly as written."""
    html = str(format_ai_text("```php\n$name = $first.$last;\n```"))
    assert "<pre><code>$name = $first.$last;\n</code></pre>" in html
    assert "math-inline" not in html


def test_inline_code_is_kept_and_escaped():
    """N6: `inline code` with $ and < stays as code and is escaped."""
    html = str(format_ai_text("Run `echo $HOME` or write `<br>` in HTML."))
    assert "<code>echo $HOME</code>" in html
    assert "<code>&lt;br&gt;</code>" in html
    assert "math-inline" not in html