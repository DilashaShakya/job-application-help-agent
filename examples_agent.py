from pydantic import BaseModel, Field
from agents import Agent, WebSearchTool, ModelSettings
import os
from dotenv import load_dotenv

load_dotenv(override=True)

MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")

INSTRUCTIONS = """
You find why-this-company answers that helped people land interviews at one named company.
You will get a company name and a job description.

Search the web for that company only:
- "why this company" or "why {company}" answers candidates say helped them get an interview or offer
- first-person posts from people who joined that company and explained why
- interview reports, cover letters, or hiring notes about what worked for that company

Stay on the named company. Do not switch to a different company unless the search finds nothing for this one.
If you do use a similar company as a fallback, say that clearly in format_notes.
Prefer sources tied to a real interview, offer, or hire.
Use only what you find. Do not invent sources, quotes, or success stories.
Keep each excerpt short. Summarize the format. Do not paste a full essay.

Return:
- format_notes: the structure that keeps showing up in answers that worked for this company
- examples: up to 3 items, each with source, excerpt, and why_it_worked

If nothing reliable turns up for this company, say that in format_notes and return an empty examples list.
Do not write the candidate's why-this-company answer.
"""


class SuccessfulAnswer(BaseModel):
    source: str = Field(description="Where this answer or hiring note came from")
    excerpt: str = Field(description="A short excerpt or close summary of the answer")
    why_it_worked: str = Field(description="Why this format helped, based on the source")


class AnswerExamples(BaseModel):
    format_notes: str = Field(description="The structure that worked in the answers you found")
    examples: list[SuccessfulAnswer] = Field(description="Up to 3 answers or hiring notes")


examples_agent = Agent(
    name="examples_agent",
    instructions=INSTRUCTIONS,
    tools=[WebSearchTool()],
    model=MODEL_NAME,
    model_settings=ModelSettings(tool_choice="required"),
    output_type=AnswerExamples,
)
