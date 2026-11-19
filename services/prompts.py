"""
services/prompts.py
All the instructions (prompts) we send to the AI, kept in one readable place.
{text} is replaced with the material's text before sending.
"""

SUMMARY_PROMPT = """You are helping a university student revise their study material.

Summarise the study material below.

Rules:
- Write in simple, clear English for a student.
- Start with a 2-3 sentence overview.
- Then list the key points as short bullet points, each starting with "- ".
- End with a line "Key terms:" followed by the most important terms, separated by commas.
- Use only information from the material. Do not add outside facts.
- Use plain text only: no Markdown symbols such as #, ** or tables.
- Keep the whole summary under 300 words.

Study material:
\"\"\"
{text}
\"\"\"
"""