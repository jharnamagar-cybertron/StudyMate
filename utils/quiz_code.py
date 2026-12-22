"""
utils/quiz_code.py
Turns a quiz's database id into a short code that mixes letters and numbers.

    quiz_code(1)  ->  "QZ-DUCV"
    quiz_code(2)  ->  "QZ-RNPQ"
    quiz_code(3)  ->  "QZ-5H2K"

How it works (no database change needed):
1. Scramble the id:  number = (id x MULTIPLIER) mod TOTAL_CODES
   MULTIPLIER is an ODD number and TOTAL_CODES is a power of 2, so two
   different ids can never give the same number. Every code is unique.
2. Write that number using 32 symbols (like normal numbers use 10 symbols).
   We leave out 0, O, 1 and I because they are easy to confuse.
"""

CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # 32 easy-to-read symbols
CODE_LENGTH = 4                                    # characters after "QZ-"
TOTAL_CODES = len(CODE_ALPHABET) ** CODE_LENGTH    # 32^4 = 1,048,576 possible codes
MULTIPLIER = 387_419                               # must be an ODD number


def quiz_code(quiz_id):
    """Return a code such as 'QZ-DUCV' for the given quiz id."""
    number = (int(quiz_id) * MULTIPLIER) % TOTAL_CODES

    characters = []
    for _ in range(CODE_LENGTH):
        number, remainder = divmod(number, len(CODE_ALPHABET))
        characters.append(CODE_ALPHABET[remainder])

    # The last remainder is the first character, so reverse the list
    return "QZ-" + "".join(reversed(characters))