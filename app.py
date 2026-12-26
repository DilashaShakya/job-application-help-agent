import json
import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pipeline import run_pipeline

load_dotenv(override=True)

ROOT = Path(__file__).resolve().parent
WEB_DIST = ROOT / "web" / "dist"

app = FastAPI(title="Why This Company")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnswerRequest(BaseModel):
    company_name: str
    role_description: str
    tone: str = "Auto"
    personal_reason: str = ""


@app.post("/api/answers")
async def create_answers(payload: AnswerRequest):
    async def event_stream():
        try:
            async for update in run_pipeline(
                payload.company_name,
                payload.role_description,
                payload.tone,
                payload.personal_reason,
            ):
                yield json.dumps(update) + "\n"
        except ValueError as error:
            yield json.dumps({"error": str(error), "done": True}) + "\n"
        except Exception as error:
            text = str(error).lower()
            if "credit_balance_exhausted" in text or "no credits remaining" in text or "insufficient_quota" in text:
                message = "OpenAI credits are exhausted. Add credits, then try again."
            elif "rate limit" in text or "429" in text:
                message = "OpenAI rate-limited this request. Wait a moment and try again."
            else:
                message = "Something went wrong while writing the answers."
            print(f"Answer run failed: {error}")
            yield json.dumps({"error": message, "done": True}) + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")


if WEB_DIST.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_react(full_path: str):
        file_path = WEB_DIST / full_path
        if full_path and file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        index_path = WEB_DIST / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="UI is not built yet")
        return FileResponse(index_path)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7867))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
