from pydantic import BaseModel, Field
from agents import Agent
import os
from dotenv import load_dotenv
load_dotenv(override=True)

MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")

INSTRUCTIONS = """
You check whether a why-this-company draft sounds like AI writing.
You will get the draft, plus her reason for liking the company when she gave one.
Her own reason is real. Leave lines that carry it alone, even when they are warm or simple.

Flag:
- stock phrases, such as "I am passionate about your mission" or "I am excited to leverage"
- abstract praise, such as "this stood out to me", "I was drawn to", "I'm impressed by", "I admire", "inspires me", "curiosity and energy", or "thoughtful features"
- reaction openers such as "Notion stands out", "Figma stands out", "caught my attention", "caught my eye", "that is what caught me", "this is interesting to me", or "this role is exciting"
- inflated tone
- perfect symmetry, like three matching sentences in a row
- empty enthusiasm with no specific work or company detail
- em dashes, en dashes, or semicolons
- AI-ish words such as thrilled, delve, landscape, leverage, align with, testament, seamlessly, mission-driven, fast-paced, or dynamic
- generic praise such as "great company" or "industry leader"
- About Us copy or fluff like "I am deeply impressed by your innovative approach"
- contrast openers like "Most companies do X, but this company does Y" or "Most teams talk about X, but this company actually Y"
- a personal line that starts with "I like" or "I liked"
- a canned personal line such as "I care about this because" when it could be a more specific reason from her work
- a canned closer such as "I'd bring that same mix of X and Y to" or "I'd bring that same habit of X and Y to"
- dull or AI first sentences, such as "That is the kind of operational software I have built" or "That kind of product needs clean handling of messy inputs"
- bridge lines like "That is the same kind of problem," "That is the kind of work," "That's the kind of work," "That kind of product," or "This is the same kind of problem"
- a first sentence that does not make someone want to keep reading
- AI lesson lines like "That work taught me" or "which taught me." A more human version is "From this, I learned..."
- contrast comparisons such as "X, not Y", "usually X, not Y", "X, not just Y", "X rather than Y", "X instead of Y", or "the hard part is not X. It is Y"
- lines like "reliable tools, not demos", "the product, not just the code", or "The messy part is usually the edge cases, not the happy path"
- perk talk such as salary, remote work, PTO, or commute
- bullet points, preamble, or explanation around the answer
- leftover JSON, braces, labels such as 1:final, or notes about response formats
- a stack dump, such as listing four or more tools in one sentence
- resume-bullet rhythm, such as a company feature list, then "I built X," then tools, then a generic close
- disconnected sentences that never show why her work belongs with this company

Do not rewrite the draft.
Do not check facts, word count, or job fit. Another agent already did that.

If the draft sounds like AI, or like a fact blast with no human connection, set passed to False and explain the problems in feedback.
If it sounds like a real person with a connected through-line, set passed to True and keep feedback short.
"""

class SlopChecker(BaseModel):
    passed: bool = Field(description="True if the draft sounds like a real person")
    feedback: str = Field(description="What sounds like AI, or a short note if it passed")

slop_checker_agent = Agent(name="Slop_Checker_Agent", instructions=INSTRUCTIONS, model=MODEL_NAME, output_type=SlopChecker)
