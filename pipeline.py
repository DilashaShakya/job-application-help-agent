import asyncio
import json
import re

from dotenv import load_dotenv
from fit_agent import fit_agent
from critic_agent import critic_agent
from slop_checker_agent import slop_checker_agent
from research_agent import research_agent
from facts_agent import facts_agent
from examples_agent import examples_agent
from writer_agent import writer_agent
from agents import Runner
from candidate_profile import linkedin, load_stories, resume, resume2, projects

load_dotenv(override=True)


JUNK_CUT = re.compile(
    r"(?:"
    r"\d+\s*:\s*final\b|"
    r"response formats?\b|"
    r"code omitted to save space|"
    r"<\|[^|>]{0,40}\|>|"
    r"\bfinal_answer\b|"
    r"\boutput_type\b"
    r")",
    re.IGNORECASE,
)
TRAILING_JSON = re.compile(r'([.!?]["\u201d\u2019]?)\s*[\]\}].*$', re.DOTALL)
TRAILING_MARKS = re.compile(r"[\s\]\}]+$")
TRAILING_QUOTE = re.compile(r'["\u201d\u2019]+$')
JSON_WRAPPER = re.compile(r'^\s*\{\s*"(?:answers|drafts)"\s*:\s*\[\s*"?', re.IGNORECASE)
CONTRAST = re.compile(
    r"(,\s*not\s+|;\s*not\s+|\bnot just\b|\brather than\b|\binstead of\b|\bis not\b.{0,60}[.!?]\s*(It|That|The)\b|\bhard part is not\b)",
    re.IGNORECASE,
)
CANNED_HOOK = re.compile(
    r"\b(stands out|caught my attention|caught my eye|caught me|what caught|stood out(?: to me)?|interesting to me|exciting to me|is interesting because|feels exciting|makes this role exciting|dr(?:ew|aws) me|drawn to|pull(?:s|ed) me)\b",
    re.IGNORECASE,
)
CANNED_BRIDGE = re.compile(
    r"\b((?:that|this|it)(?:'s| is) the (?:same )?kind of|\bkind of\b|\btaught me\b|\bi liked?\b)",
    re.IGNORECASE,
)
PERSONAL_CLAIM = re.compile(
    r"\bI(?:'ve| have) (?:\w+ )?(?:seen|felt|noticed|watched|loved|admired)\b[^.!?]*|\bI(?:'ve| have) always\b[^.!?]*|\bfrustrat\w+",
    re.IGNORECASE,
)
MAX_REWRITES = 3
REPEATED_PHRASES = ["on this team", "i care about", "works best when", "i want to help"]
TECH_NAME = re.compile(
    r"\b(React|TypeScript|JavaScript|Python|Rails|Ruby on Rails|PostgreSQL|Redis|OpenAI(?: Agents SDK| API)?|Next\.js|Django|FastAPI|Docker|SQLite|Streamlit|Node\.js|Express|Socket\.IO|Spring Boot|Gradio|Pydantic|Vite|WebSockets)\b",
    re.IGNORECASE,
)
SOURCE_NAMES = [
    "Know Your Document",
    "Digital Twin",
    "Deep Research",
    "Agent Playground",
    "Attrition Predictor",
    "Inventory Management",
    "Figma-to-frontend",
    "SummarizerBuddy",
    "Off the Map",
    "Memory Game",
    "CanvasFlow",
    "Centsible",
    "SaathiVerse",
    "PeekAboo",
    "PROJXON",
    "WhyNot",
    "MyHLP",
    "EMDC",
    "Beacon",
    "Arux",
    "Twin",
]


def _extract_from_json(text: str) -> str:
    stripped = text.strip()
    if not (stripped.startswith("{") or stripped.startswith("[")):
        return text
    candidates = [stripped, stripped.rstrip("]} \n")]
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and isinstance(data.get("drafts"), list) and data["drafts"]:
            first = data["drafts"][0]
            if isinstance(first, dict) and first.get("answer"):
                return str(first["answer"])
            return str(first)
        if isinstance(data, dict) and isinstance(data.get("answers"), list) and data["answers"]:
            return str(data["answers"][0])
        if isinstance(data, list) and data:
            first = data[0]
            if isinstance(first, dict) and first.get("answer"):
                return str(first["answer"])
            return str(first)
        if isinstance(data, str):
            return data
    return text


def clean_answer(text: str) -> str:
    text = (text or "").strip()
    text = text.replace("—", ", ").replace("–", ", ")
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = _extract_from_json(text)

    cut_junk = False
    match = JUNK_CUT.search(text)
    if match:
        text = text[: match.start()]
        cut_junk = True

    trimmed = TRAILING_JSON.sub(r"\1", text)
    if trimmed != text:
        cut_junk = True
        text = trimmed

    text = JSON_WRAPPER.sub("", text)
    text = TRAILING_MARKS.sub("", text)
    if cut_junk:
        text = TRAILING_QUOTE.sub("", text)
    return text.strip()


def word_count(text: str) -> int:
    return len(text.split()) if text and text.strip() else 0


def opening_key(text: str) -> str:
    words = (text or "").split()
    return " ".join(words[:5]).lower()


def has_contrast(text: str) -> bool:
    return bool(CONTRAST.search(text or ""))


def has_stack_dump(text: str) -> bool:
    for sentence in re.split(r"[.!?]", text or ""):
        if len(TECH_NAME.findall(sentence)) >= 4:
            return True
    return False


def mentioned_sources(text: str) -> list[str]:
    lower = (text or "").lower()
    hits = []
    for name in SOURCE_NAMES:
        index = lower.find(name.lower())
        if index >= 0:
            hits.append((index, name))
    hits.sort()
    return [name for _, name in hits]


def primary_mentioned(text: str) -> str:
    names = mentioned_sources(text)
    return names[0] if names else ""


def writer_drafts(writer_output) -> list[dict]:
    drafts = []
    for item in (writer_output.drafts or [])[:3]:
        answer = clean_answer(item.answer)
        source = (item.primary_source or "").strip() or primary_mentioned(answer)
        drafts.append({"source": source, "answer": answer})
    return drafts


def unsourced_claims(text: str, company_name: str, personal_text: str) -> list[str]:
    """Personal lines that her reason and stories do not contain."""
    text = (text or "").replace("\u2019", "'")
    known = (personal_text or "").replace("\u2019", "'").lower()
    uses_product = re.compile(
        rf"\bI (?:\w+ )?used? {re.escape(company_name)}\b[^.!?]*", re.IGNORECASE
    )
    matches = list(PERSONAL_CLAIM.finditer(text)) + list(uses_product.finditer(text))
    return [match.group(0) for match in matches if match.group(0).lower() not in known]


def draft_notes(answer: str, company_name: str, personal_text: str) -> list[str]:
    """Rule checks on one draft. No model call."""
    notes = []
    if has_contrast(answer):
        notes.append('Remove the contrast comparison such as "X, not Y" or "instead of". Say the positive point directly.')
    for match in CANNED_HOOK.finditer(answer):
        notes.append(f'Remove the canned reaction "{match.group(0)}". State the company detail itself.')
    for match in CANNED_BRIDGE.finditer(answer):
        notes.append(f'Remove the canned phrase "{match.group(0)}". Say it plainly.')
    if has_stack_dump(answer):
        notes.append("Remove the tool list. Name at most two tools.")
    for claim in unsourced_claims(answer, company_name, personal_text):
        notes.append(f'"{claim}" is a personal claim she never made. Remove it.')
    count = word_count(answer)
    if count < 80 or count > 130:
        notes.append(f"This draft is {count} words. Keep it between 80 and 130 words.")
    return notes


def overlap_notes(drafts: list[dict]) -> list[list[str]]:
    """What each draft repeats from the drafts before it."""
    all_notes = []
    for index, draft in enumerate(drafts):
        earlier = drafts[:index]
        text = draft["answer"].lower()
        notes = []
        if draft["source"] and draft["source"].lower() in {item["source"].lower() for item in earlier}:
            notes.append(f'Another draft already uses {draft["source"]}. Use a different internship or project.')
        elif "arux" in text and any("arux" in item["answer"].lower() for item in earlier):
            notes.append("Another draft already uses Arux. Use a different internship or project.")
        if opening_key(text) in {opening_key(item["answer"]) for item in earlier}:
            notes.append("Another draft opens the same way. Use a different first sentence.")
        for phrase in REPEATED_PHRASES:
            if phrase in text and any(phrase in item["answer"].lower() for item in earlier):
                notes.append(f'Another draft already says "{phrase}". Word this differently.')
        all_notes.append(notes)
    return all_notes


async def review_draft(answer: str, review_context: str, personal_reason: str) -> list[str]:
    """Ask the recruiter critic and the slop checker at the same time."""
    critic_result, slop_result = await asyncio.gather(
        Runner.run(critic_agent, f"Draft:\n{answer}\n\n{review_context}"),
        Runner.run(slop_checker_agent, f"Draft:\n{answer}\n\nHer reason:\n{personal_reason or 'None given.'}"),
    )
    checks = [critic_result.final_output, slop_result.final_output]
    return [check.feedback for check in checks if not check.passed]


async def revise_drafts(drafts: list[dict], notes: list[list[str]], writer_message: str) -> list[dict]:
    """Rewrite all the drafts in one call, so the writer can see what the others already say."""
    sections = []
    for index, (draft, items) in enumerate(zip(drafts, notes), start=1):
        fixes = "\n".join(f"- {item}" for item in items) or "Good as is"
        sections.append(
            f"Draft {index} (primary_source: {draft['source']}):\n{draft['answer']}\nRevision notes:\n{fixes}"
        )
    result = await Runner.run(
        writer_agent, f"{writer_message}\n\nPrevious drafts:\n\n" + "\n\n".join(sections)
    )
    updated = list(drafts)
    for index, new_draft in enumerate(writer_drafts(result.final_output)[: len(drafts)]):
        if notes[index] and new_draft["answer"]:
            updated[index] = new_draft
    return updated


def serialize_facts(facts_output) -> list[dict]:
    facts = []
    for item in getattr(facts_output, "facts", [])[:6]:
        title = (item.title or "").strip()
        detail = (item.detail or "").strip()
        if title and detail:
            facts.append({"title": title, "detail": detail})
    return facts


async def load_company_facts(company_name: str, role_description: str) -> list[dict]:
    try:
        facts_result = await Runner.run(
            facts_agent,
            f"Company: {company_name}\nJob description: {role_description}",
        )
        return serialize_facts(facts_result.final_output)
    except Exception:
        return []


def serialize_examples(examples_output) -> dict:
    notes = (getattr(examples_output, "format_notes", "") or "").strip()
    examples = []
    for item in getattr(examples_output, "examples", [])[:3]:
        source = (item.source or "").strip()
        excerpt = (item.excerpt or "").strip()
        why_it_worked = (item.why_it_worked or "").strip()
        if source and excerpt:
            examples.append(
                {
                    "source": source,
                    "excerpt": excerpt,
                    "why_it_worked": why_it_worked,
                }
            )
    return {"format_notes": notes, "examples": examples}


async def load_answer_examples(company_name: str, role_description: str) -> dict:
    try:
        examples_result = await Runner.run(
            examples_agent,
            f"Company: {company_name}\nJob description: {role_description}",
        )
        return serialize_examples(examples_result.final_output)
    except Exception:
        return {"format_notes": "", "examples": []}


def format_examples_for_writer(example_pack: dict) -> str:
    notes = (example_pack or {}).get("format_notes") or "No extra format notes found."
    lines = [f"Format notes:\n{notes}", "", "Examples:"]
    examples = (example_pack or {}).get("examples") or []
    if not examples:
        lines.append("None found.")
        return "\n".join(lines)
    for index, item in enumerate(examples, start=1):
        lines.append(f"{index}. Source: {item.get('source', '')}")
        lines.append(f"Excerpt: {item.get('excerpt', '')}")
        if item.get("why_it_worked"):
            lines.append(f"Why it worked: {item['why_it_worked']}")
        lines.append("")
    return "\n".join(lines).strip()


def resolve_tone(selected_tone: str, research_tone: str) -> str:
    selected = (selected_tone or "Auto").strip().lower()
    if selected in {"strict", "fun", "warm"}:
        return selected
    inferred = (research_tone or "").strip().lower()
    if inferred in {"strict", "fun", "warm"}:
        return inferred
    return "warm"


async def run_pipeline(
    company_name: str,
    role_description: str,
    selected_tone: str,
    personal_reason: str = "",
):
    company_name = (company_name or "").strip()
    role_description = (role_description or "").strip()
    personal_reason = (personal_reason or "").strip()
    if not company_name:
        raise ValueError("Please provide a company name")
    if not role_description:
        raise ValueError("Please provide a job description")

    stories = load_stories()
    personal_text = f"{personal_reason}\n{stories}"
    profile_text = f"""
Resume:
{resume}

AI Resume:
{resume2}

LinkedIn:
{linkedin}

Projects:
{json.dumps(projects, indent=2)}
"""

    yield {"status": "Researching the company and role"}
    facts_task = asyncio.create_task(load_company_facts(company_name, role_description))
    examples_task = asyncio.create_task(load_answer_examples(company_name, role_description))
    research_task = asyncio.create_task(
        Runner.run(
            research_agent,
            f"Company: {company_name}\nJob description: {role_description}",
        )
    )

    pending = {facts_task, research_task, examples_task}
    research = None
    facts = None
    example_pack = None
    while pending:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        if facts_task in done and facts is None:
            facts = facts_task.result()
            yield {"status": "Found company facts", "facts": facts}
        if examples_task in done and example_pack is None:
            example_pack = examples_task.result()
            yield {"status": "Found answers that worked"}
        if research_task in done and research is None:
            research = research_task.result().final_output

    tone = resolve_tone(selected_tone, research.company_tone)

    # The critic and the writer both read this.
    context = f"""
Company: {company_name}
Job description: {role_description}

Company research:
company_info: {research.company_info}
product_team: {research.product_team}
role_requirements: {research.role_requirements}

Tone:
{tone}

Her reason for liking this company:
{personal_reason or "None given."}

Her stories:
{stories or "None given."}

Candidate profile:
{profile_text}
"""

    yield {"status": "Matching your experience to the role", "tone": tone}
    fit_result = await Runner.run(fit_agent, context)
    fit = fit_result.final_output

    writer_message = f"""
{context}

Matching skills: {fit.matching_skills}
Matching projects: {fit.matching_projects}
Company looking for: {fit.company_looking_for}

Answers that worked:
{format_examples_for_writer(example_pack or {})}
"""

    yield {"status": "Writing 3 answers", "tone": tone}
    writer_result = await Runner.run(writer_agent, writer_message)
    drafts = writer_drafts(writer_result.final_output)
    if not drafts:
        raise RuntimeError("The writer returned no drafts")

    yield {"status": "Reviewing the answers", "tone": tone}
    reviews = await asyncio.gather(
        *(review_draft(draft["answer"], context, personal_reason) for draft in drafts)
    )
    notes = [
        draft_notes(draft["answer"], company_name, personal_text) + overlaps + review
        for draft, overlaps, review in zip(drafts, overlap_notes(drafts), reviews)
    ]

    # The first rewrite handles all the feedback. Later ones only run if a rule is still broken.
    for _ in range(MAX_REWRITES):
        if not any(notes):
            break
        yield {"status": "Polishing the answers", "tone": tone}
        drafts = await revise_drafts(drafts, notes, writer_message)
        notes = [
            draft_notes(draft["answer"], company_name, personal_text) + overlaps
            for draft, overlaps in zip(drafts, overlap_notes(drafts))
        ]
    if any(notes):
        print(f"Rules still broken after {MAX_REWRITES} rewrites: {notes}")

    answers = [draft["answer"] for draft in drafts]
    yield {"status": "Done", "tone": tone, "answers": answers, "facts": facts or [], "done": True}
