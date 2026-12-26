# Why This Company

A web app that drafts answers to "Why this company?" for a job application.

I built this for my own applications. You enter a company name, a job description, and a tone. The app researches the company, matches that research to my resume, LinkedIn, and projects, then writes 3 drafts I can compare and copy.

<img width="1258" height="656" alt="image" src="https://github.com/user-attachments/assets/24f9138d-af35-4da7-af2f-5f747e55d70f" />


## How it works

1. Research agents look up the company, the role, a few specific facts, and why-this-company answers that helped people get interviews.
2. A fit agent matches those notes to my background.
3. A writer drafts 3 answers. Each one uses a different primary internship or project, and follows the format from answers that worked.
4. A recruiter critic checks company fit, proof, and made-up personal claims. A writing checker reviews voice. Drafts with problems get rewritten.

The personal part comes from me. I can type why I like the company in the form, and `stories.md` holds true stories about my work that the writer can use.

The goal is a specific answer a recruiter can actually read: what the company is doing, and how my experience fits that work. It also provides a space where I can learn interesting facts about a company.

## Stack

- Python, FastAPI, OpenAI Agents SDK
- React, Vite

## Setup

You need Python 3.12 or newer, Node.js, and an OpenAI API key.

```bash
pip install openai-agents fastapi uvicorn python-dotenv pypdf pydantic
```

Create a `.env` file in this folder:

```bash
OPENAI_API_KEY=your_openai_api_key
```

Keep this file private.

Add your own `resume.pdf`, `AI_Resume.pdf`, and `linkedin.pdf` to this folder. You can also add a `stories.md` file, with each story under a `## Question` heading. These files are personal, so they are not in the repo.

## Run

```powershell
cd web
npm install
npm run build
cd ..
python app.py
```

Open http://127.0.0.1:7867
