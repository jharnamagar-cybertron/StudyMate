"""
check_ai.py
Run this once to check the AI setup before building AI features:

    python check_ai.py

It checks the .env settings, lists the Gemini "flash" models your key can use,
sends one short test message, and checks that pypdf is installed.
The API key itself is never printed.
"""
from config import Config


def main():
    print("=== StudyMate AI setup check ===")

    # 1. Settings from .env
    if not Config.GEMINI_API_KEY:
        print("PROBLEM: GEMINI_API_KEY is missing in .env")
        return
    if not Config.GEMINI_MODEL:
        print("PROBLEM: GEMINI_MODEL is missing in .env")
        return
    print("OK: GEMINI_API_KEY is set (hidden)")
    print(f"OK: GEMINI_MODEL = {Config.GEMINI_MODEL}")

    # 2. The packages
    try:
        import pypdf
        print(f"OK: pypdf {pypdf.__version__} is installed")
    except ImportError:
        print("PROBLEM: pypdf is not installed. Run: pip install pypdf")
        return

    try:
        from google import genai
    except ImportError:
        print("PROBLEM: google-genai is not installed. Run: pip install google-genai")
        return

    client = genai.Client(api_key=Config.GEMINI_API_KEY)

    # 3. Which flash models can this key use?
    print("\nFlash models your key can use:")
    try:
        for model in client.models.list():
            actions = getattr(model, "supported_actions", None) or []
            if "flash" in model.name and "generateContent" in actions:
                print("   ", model.name.replace("models/", ""))
    except Exception as error:
        print("PROBLEM: could not connect to Gemini:", error)
        print("Check your internet connection and that the API key is correct.")
        return

    # 4. One short test message
    print(f"\nSending a test message to {Config.GEMINI_MODEL} ...")
    try:
        response = client.models.generate_content(
            model=Config.GEMINI_MODEL,
            contents="Reply with exactly this sentence: StudyMate AI is working.",
        )
        print("Reply:", response.text)
        print("\nSUCCESS: the AI setup works.")
    except Exception as error:
        print("PROBLEM: the test message failed:", error)
        print("If the model was not found, copy one of the names listed above into GEMINI_MODEL in .env.")


if __name__ == "__main__":
    main()