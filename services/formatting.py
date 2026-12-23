"""
services/formatting.py
Turns AI text (Markdown + LaTeX maths) into SAFE HTML for the templates. (Phase 11)

Until Phase 11, AI answers were shown as plain text, which is always safe.
Now they can contain headings, bold text, lists, tables and maths. To show these
we must output HTML, and HTML from an AI is dangerous: a malicious PDF could
make the AI write <script> tags (XSS). So the HTML is CLEANED with nh3, which
keeps only an allow-list of harmless formatting tags.

Steps in format_ai_text():
  1. Take the maths out first. Markdown would otherwise break it,
     e.g. the _ in $x_n$ means "italics" in Markdown.
  2. Convert Markdown to HTML (markdown package).
  3. Clean the HTML (nh3): anything not in ALLOWED_TAGS is removed.
  4. Put the maths back, HTML-escaped, between \( \) or \[ \] so the
     browser's KaTeX library can draw it as real maths notation.
"""
import html
import re

import markdown
import nh3
from markupsafe import Markup

# The only HTML tags allowed in AI answers. No attributes are allowed at all,
# so things like onclick=, style= and href= are always removed.
# Not allowed on purpose: script, img, a (links), iframe, form, h1 (one per page).
ALLOWED_TAGS = {
    "p", "br", "strong", "em", "ul", "ol", "li",
    "h2", "h3", "h4", "h5", "h6",
    "table", "thead", "tbody", "tr", "th", "td",
    "code", "pre", "blockquote", "hr",
}

# Maths patterns, in this order: display maths first, then inline maths.
# Each item: (regular expression, True if it is display maths on its own line)
MATH_PATTERNS = [
    (re.compile(r"\$\$(.+?)\$\$", re.DOTALL), True),     # $$ ... $$
    (re.compile(r"\\\[(.+?)\\\]", re.DOTALL), True),     # \[ ... \]
    (re.compile(r"\\\((.+?)\\\)", re.DOTALL), False),    # \( ... \)
    # $ ... $ on one line, not starting or ending with a space (so "$5 and $10" is left alone)
    (re.compile(r"(?<![\\$])\$(?!\s)([^\n$]+?)(?<!\s)\$"), False),
]


def _take_out_maths(text):
    """Replace every maths formula with a placeholder like MATHPLACEHOLDER0END."""
    saved = []

    def keep(match, is_display):
        saved.append((match.group(1), is_display))
        return f"MATHPLACEHOLDER{len(saved) - 1}END"

    for pattern, is_display in MATH_PATTERNS:
        text = pattern.sub(lambda match, d=is_display: keep(match, d), text)
    return text, saved


def _put_back_maths(html_text, saved):
    """Replace the placeholders with the formulas, HTML-escaped (so they are always safe)."""
    for number, (formula, is_display) in enumerate(saved):
        safe_formula = html.escape(formula.strip())
        if is_display:
            replacement = f'<span class="math-display">\\[{safe_formula}\\]</span>'
        else:
            replacement = f'<span class="math-inline">\\({safe_formula}\\)</span>'
        html_text = html_text.replace(f"MATHPLACEHOLDER{number}END", replacement)
    return html_text


def format_ai_text(text):
    """Return AI text as safe HTML (used in templates as {{ text | ai_format }})."""
    if not text:
        return Markup("")

    text, saved_maths = _take_out_maths(text)

    raw_html = markdown.markdown(
        text,
        # tables: | a | b |   sane_lists: normal lists   nl2br: keep line breaks
        # fenced_code: ``` code blocks ``` (useful for programming subjects)
        extensions=["tables", "sane_lists", "nl2br", "fenced_code"],
    )

    clean_html = nh3.clean(raw_html, tags=ALLOWED_TAGS, attributes={})

    # Markup tells Jinja "this HTML is already safe, don't escape it again"
    return Markup(_put_back_maths(clean_html, saved_maths))