from pydantic import BaseModel, Field
from agents import Agent, WebSearchTool, ModelSettings
import os
from dotenv import load_dotenv

load_dotenv(override=True)

MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")

INSTRUCTIONS = """
You find interesting, specific facts about a company for a job applicant.
You will get a company name and a job description.
Search the web for recent, concrete details: products, launches, customers, technical bets, culture, or news.
Use only what you find. Do not invent facts.
Skip generic lines like "they value innovation" or "they are a market leader."
Prefer facts a candidate could actually mention in a why-this-company answer.
Return 4 to 6 facts. Each fact needs a short title and one or two plain sentences.
Do not write the why-this-company answer.
"""


class CompanyFact(BaseModel):
    title: str = Field(description="A short label for the fact")
    detail: str = Field(description="One or two specific sentences about the fact")


class CompanyFacts(BaseModel):
    facts: list[CompanyFact] = Field(description="Interesting, specific facts about the company")


facts_agent = Agent(
    name="facts_agent",
    instructions=INSTRUCTIONS,
    tools=[WebSearchTool()],
    model=MODEL_NAME,
    model_settings=ModelSettings(tool_choice="required"),
    output_type=CompanyFacts,
)
