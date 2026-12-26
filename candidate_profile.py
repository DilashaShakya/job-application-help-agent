from pathlib import Path
from pypdf import PdfReader
import json
import re

def read_pdf(path: str) -> str:
    reader = PdfReader(path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text
    return text


def load_stories(path: str = "stories.md") -> str:
    """Return the answered questions in stories.md. Unanswered ones are skipped."""
    file = Path(path)
    if not file.exists():
        return ""
    stories = []
    for section in re.split(r"^## ", file.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        question, _, answer = section.partition("\n")
        if answer.strip():
            stories.append(f"{question.strip()}\n{answer.strip()}")
    return "\n\n".join(stories)


linkedin = read_pdf("linkedin.pdf")
resume = read_pdf("resume.pdf")
resume2 = read_pdf("AI_Resume.pdf")


with open("projects.json", "r", encoding="utf-8") as f:
    projects = json.load(f)
