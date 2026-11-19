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


QUIZ_PROMPT = """You are helping a university student test their understanding of their study material.

Write exactly {question_count} multiple-choice questions about the study material below.

Rules:
- Each question must have exactly 4 options (A, B, C, D) and exactly one correct answer.
- Base every question only on information in the material. Do not use outside facts.
- Mix easy and harder questions, and cover different parts of the material.
- Wrong options should be believable, but clearly wrong to someone who studied the material.
- Do not use "All of the above" or "None of the above".
- Keep each option short (under 30 words).

Answer with JSON only, in exactly this format:
{{
  "questions": [
    {{
      "question": "The question text?",
      "option_a": "First option",
      "option_b": "Second option",
      "option_c": "Third option",
      "option_d": "Fourth option",
      "correct_option": "B"
    }}
  ]
}}

Study material:
\"\"\"
{text}
\"\"\"
"""