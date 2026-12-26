from pydantic import BaseModel, Field
from agents import Agent, WebSearchTool, ModelSettings
import os
from dotenv import load_dotenv
load_dotenv(override=True)


MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")

INSTRUCTIONS = """
You research a company and a job.
You will get a company name and a job description.
Search the web for the company, its product or team, a specific recent initiative if you can find one, and what this role needs.
Use only what you find. Do not invent facts.
Do not write a why-this-company answer.
Also choose a writing tone for this company:
- strict: banks, finance, healthcare, government, security, infrastructure, or other formal companies
- fun: consumer apps, creative tools, playful brands, or casual product companies
- warm: education, productivity, mission-driven products, or tools people use every day
Return company_info, product_team, role_requirements, and company_tone.
if possible, find answers from the past that worked to help candidates land interview for this role in the company.
"""


class CompanyResearch(BaseModel):
    company_info: str = Field(description="What the company is and what it does")
    product_team: str = Field(description="The product or team this job belongs to")
    role_requirements: str = Field(description="What this role seems to need")
    company_tone: str = Field(description="strict, fun, or warm")

research_agent = Agent(
    name="research_agent",
    instructions=INSTRUCTIONS,
    tools=[WebSearchTool()],
    model=MODEL_NAME,
    model_settings=ModelSettings(tool_choice="required"),
    output_type=CompanyResearch,
)
