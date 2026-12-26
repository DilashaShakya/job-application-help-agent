from pydantic import BaseModel, Field
from agents import Agent
import os
from dotenv import load_dotenv
load_dotenv(override=True)


MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-5.4-mini")

INSTRUCTIONS = """
You compare a candidate profile to a company and a job.
You will get the candidate resume, LinkedIn, and GitHub projects, plus company research notes and the job description.
Use only facts from those materials. Do not invent skills, projects, or experience.
Do not write the why-this-company answer.
Return matching_skills, matching_projects, and company_looking_for.
Put the closest matching projects first. Prefer the project or internship whose work is nearest to this company's product and this role.
If a list has nothing real to add, return an empty list.
"""


class FitResult(BaseModel):
    matching_skills: list[str] = Field(description="Skills from the candidate profile that match this job")
    matching_projects: list[str] = Field(description="Projects from the candidate profile that match this job")
    company_looking_for: list[str] = Field(description="What the company and this role seem to want")

fit_agent = Agent(name="fit_agent", instructions=INSTRUCTIONS, model=MODEL_NAME, output_type=FitResult)
