r"""
services/formatting.py
Turns AI text (Markdown + LaTeX maths) into SAFE HTML for the templates. (Phase 11)

Until Phase 11, AI answers were shown as plain text, which is always safe.
Now they can contain headings, bold text, lists, tables, code and maths. To show
these we must output HTML, and HTML from an AI is dangerous: a malicious PDF could
make the AI write <script> tags (XSS). So:
  - any raw HTML the AI writes is shown as TEXT (& and < are escaped), and
  - the final HTML is CLEANED with nh3, keeping only harmless formatting tags.

Steps in format_ai_text():
  1. Take out code blocks and `inline code` (Review 3, N6), so maths and Markdown
     never change code (PHP and shell code use $ signs).
  2. Take out maths ($...$, $$...$$, \(...\), \[...\]), so Markdown can't break it
     (the _ in $x_n$ means "italics" in Markdown).
  3. Escape & and < in the rest (Review 3, N5): we never want raw HTML from the AI,
     so "<title>" or "x<y" is shown as text instead of being treated as a tag.
     > is kept, so Markdown "> quotes" still work.
  4. Convert Markdown to HTML (markdown package).
  5. Clean the HTML with nh3: anything not in ALLOWED_TAGS is removed. (Second layer.)
  6. Put the maths back, HTML-escaped, between \( \) or \[ \] for KaTeX.
  7. Put the code back, HTML-escaped, inside <pre><code> or <code>.

This docstring is a raw string (it starts with the letter r) because it contains \( and \[.
(Review 3, N7: otherwise Python 3.14 prints a SyntaxWarning.)
"""
import html
import re
import secrets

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

# Code: fenced blocks (```lang ... ```) and `inline code`
FENCED_CODE = re.compile(r"^```[^\n]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`([^`\n]+)`")

# Maths patterns, in this order: display maths first, then inline maths.
# Each item: (regular expression, True if it is display maths on its own line)
MATH_PATTERNS = [
    (re.compile(r"\$\$(.+?)\$\$", re.DOTALL), True),     # $$ ... $$
    (re.compile(r"\\\[(.+?)\\\]", re.DOTALL), True),     # \[ ... \]
    (re.compile(r"\\\((.+?)\\\)", re.DOTALL), False),    # \( ... \)
    # $ ... $ on one line, not starting or ending with a space (so "$5 and $10" is left alone)
    (re.compile(r"(?<![\\$])\$(?!\s)([^\n$]+?)(?<!\s)\$"), False),
]


def _placeholder(token, kind, number):
    """
    A word that Markdown and nh3 leave alone, e.g. SMa1b2c3d4e5f6MATH0END.
    The random token changes on every call, so text in an AI answer can never
    pretend to be one of our placeholders.
    """
    return f"SM{token}{kind}{number}END"


def _take_out_code(text, token):
    """Replace code with placeholders. Returns (text, saved code blocks, saved inline code)."""
    blocks, inline = [], []

    def keep_block(match):
        blocks.append(match.group(1))
        # Blank lines around it, so Markdown treats it as its own paragraph
        return "\n\n" + _placeholder(token, "BLOCK", len(blocks) - 1) + "\n\n"

    def keep_inline(match):
        inline.append(match.group(1))
        return _placeholder(token, "CODE", len(inline) - 1)

    text = FENCED_CODE.sub(keep_block, text)
    text = INLINE_CODE.sub(keep_inline, text)
    return text, blocks, inline


def _take_out_maths(text, token):
    """Replace every maths formula with a placeholder."""
    saved = []

    def keep(match, is_display):
        saved.append((match.group(1), is_display))
        return _placeholder(token, "MATH", len(saved) - 1)

    for pattern, is_display in MATH_PATTERNS:
        text = pattern.sub(lambda match, d=is_display: keep(match, d), text)
    return text, saved


def _escape_raw_html(text):
    """Show any HTML the AI wrote as text: & first, then <. (Review 3, N5)"""
    return text.replace("&", "&amp;").replace("<", "&lt;")


def _put_back_maths(html_text, saved, token):
    """Replace the maths placeholders with the formulas, HTML-escaped."""
    for number, (formula, is_display) in enumerate(saved):
        safe_formula = html.escape(formula.strip())
        if is_display:
            replacement = f'<span class="math-display">\\[{safe_formula}\\]</span>'
        else:
            replacement = f'<span class="math-inline">\\({safe_formula}\\)</span>'
        html_text = html_text.replace(_placeholder(token, "MATH", number), replacement)
    return html_text


def _put_back_code(html_text, blocks, inline, token):
    """Replace the code placeholders with the code, HTML-escaped."""
    for number, code in enumerate(blocks):
        marker = _placeholder(token, "BLOCK", number)
        replacement = f"<pre><code>{html.escape(code)}</code></pre>"
        # Markdown wrapped the placeholder in <p>...</p>; a <pre> can't go inside a <p>
        html_text = html_text.replace(f"<p>{marker}</p>", replacement)
        html_text = html_text.replace(marker, replacement)
    for number, code in enumerate(inline):
        html_text = html_text.replace(
            _placeholder(token, "CODE", number), f"<code>{html.escape(code)}</code>"
        )
    return html_text


def format_ai_text(text):
    """Return AI text as safe HTML (used in templates as {{ text | ai_format }})."""
    if not text:
        return Markup("")

    token = secrets.token_hex(6)

    text, code_blocks, inline_code = _take_out_code(text, token)
    text, saved_maths = _take_out_maths(text, token)
    text = _escape_raw_html(text)

    raw_html = markdown.markdown(
        text,
        # tables: | a | b |   sane_lists: normal lists   nl2br: keep line breaks
        extensions=["tables", "sane_lists", "nl2br"],
    )

    clean_html = nh3.clean(raw_html, tags=ALLOWED_TAGS, attributes={})

    clean_html = _put_back_maths(clean_html, saved_maths, token)
    clean_html = _put_back_code(clean_html, code_blocks, inline_code, token)

    # Markup tells Jinja "this HTML is already safe, don't escape it again"
    return Markup(clean_html)