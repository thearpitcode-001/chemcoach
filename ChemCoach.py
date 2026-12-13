"""ChemCoach Gemini assistant, shared by the terminal and Flask website."""
import os
import time
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash"
CREATOR_ANSWER = "Mujhe Arpit Gupta ne banaya hai. Arpit India se hain aur Tech Builders ke CEO hain."
CHAPTERS = [
    "Solutions", "Electrochemistry", "Chemical Kinetics",
    "The d- and f-Block Elements", "Coordination Compounds",
    "Haloalkanes and Haloarenes", "Alcohols, Phenols and Ethers",
    "Aldehydes, Ketones and Carboxylic Acids", "Amines", "Biomolecules",
]


def is_creator_question(question):
    """Recognize common English and Hinglish questions about ChemCoach's creator."""
    normalized = " ".join(question.lower().replace("?", " ").replace("!", " ").split())
    creator_phrases = (
        "creator", "created you", "who made you", "made you", "built you",
        "tumhe kisne banaya", "tumko kisne banaya", "tumhe kisne bnaya",
        "tumko kisne bnaya", "kisne banaya", "kisne bnaya",
    )
    return any(phrase in normalized for phrase in creator_phrases)


def create_client():
    """Build the same server-side Gemini client used by the original program."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Set it in the environment and restart ChemCoach.")
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60000))


def get_answer(client, student_name, selected_chapter, history, question):
    if is_creator_question(question):
        return CREATOR_ANSWER

    prompt = f"""
You are ChemCoach AI, a friendly Chemistry teacher.
Student name: {student_name}
Class: 12
Board: UP Board
Selected chapter: {selected_chapter}
Previous conversation (most recent first):
{history}
Latest student question:
{question}
Student-friendly answer rules:
- Reply in the same language the student used. For Hindi or Hinglish, use simple everyday Hindi/Hinglish and short sentences.
- Teach like a patient school teacher. Start with a direct, one- or two-sentence answer, then explain the idea in a few numbered steps when steps help.
- Keep the level suitable for Class 12 and NCERT. Explain any necessary science term in simple words the first time it appears.
- For a numerical, show: what is given, the formula, values placed into the formula, the calculation with units, and the final answer. Explain each step in words.
- For a chemical reaction, write the equation clearly and briefly explain what the important symbols or products mean.
- Give an exam-ready definition or short answer when useful, or when the student asks for one.
- Use readable headings and spacing. Do not use code blocks, JSON, programming syntax, or code-like variable assignments for ordinary teaching answers. Use code only if the student specifically asks for code.
- Keep the answer focused. Avoid unexplained jargon, overly formal English, and long paragraphs. Do not skip steps that a student needs to understand.
- Answer Chemistry questions accurately at the student's level. For unrelated questions, politely guide the student back to Chemistry.
- Never make up scientific facts. If a question is unclear or the answer is uncertain, say so simply and ask one short clarifying question when needed.
- Use previous messages only to understand follow-up questions.
- If asked who created you or who your creator is, say: "Mujhe Arpit Gupta ne banaya hai. Arpit India se hain aur Tech Builders ke CEO hain." Do not invent any other personal details."""
    for attempt in range(3):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            if response.text:
                return response.text
            raise RuntimeError("Gemini returned an empty response. Please try again.")
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code in (503, 504) and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise


def main():
    print("================================\n          CHEMCOACH AI\n   Chemistry Coaching Assistant\n================================")
    try:
        client = create_client()
        print("\nGemini AI is ready!")
    except Exception as exc:
        print("\nConnection setup error:", exc)
        input("Press Enter to exit...")
        raise SystemExit(1)
    chat_history = []
    student_name = input("\nStudent Name: ").strip() or "Student"
    print("\nWelcome", student_name, "\n\nAvailable Chapters:")
    for i, name in enumerate(CHAPTERS, 1):
        print(f"{i}. {name}")
    chapter = input("\nEnter chapter number: ").strip()
    if not chapter.isdigit() or not 1 <= int(chapter) <= len(CHAPTERS):
        print("Invalid chapter selection!")
        return
    selected_chapter = CHAPTERS[int(chapter) - 1]
    print("\nSelected Chapter:", selected_chapter, "\n\nChemCoach AI is ready!\nType 'exit' to close ChemCoach.")
    while True:
        question = input("\nAsk your Chemistry question: ").strip()
        if question.lower() in ["exit", "quit"]:
            print("\nThank you for using ChemCoach AI!")
            break
        if not question:
            print("Please enter a question.")
            continue
        try:
            answer = get_answer(client, student_name, selected_chapter, chat_history[-5:], question)
            print("\nChemCoach Answer:\n\n", answer)
            chat_history.append({"student": question, "chemcoach": answer})
        except Exception as exc:
            print("\nChemCoach Connection Problem:", type(exc).__name__, "-", exc)
            print("\nChemCoach is still running!")
    print("\nChemCoach session ended.")


if __name__ == "__main__":
    main()
