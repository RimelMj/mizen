"""Week 2: the Mizen web API.

Run from the repo root (Qdrant running, index.py already executed, key in .env):
    uvicorn main:app --reload --app-dir backend/app
Then open http://localhost:8000/docs to try it, or:
    curl -X POST http://localhost:8000/ask -H "Content-Type: application/json" \
         -d '{"question": "Un étranger peut-il transférer ses capitaux ?"}'
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402  (also loads .env)
from search import DEFAULT_MODEL, connect, load_model  # noqa: E402

MIN_SCORE = float(os.getenv("MIZEN_MIN_SCORE", "0"))  # drop weak chunks before calling the LLM
FRONTEND_ORIGINS = os.getenv("MIZEN_CORS_ORIGINS", "http://localhost:4200").split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the heavy things once at startup, not on every request."""
    app.state.qdrant = connect()
    app.state.embedder = load_model(DEFAULT_MODEL)
    app.state.llm = generate.make_llm()
    yield


app = FastAPI(title="Mizen", description="Assistant RAG FR/AR sur le droit tunisien de l'investissement",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=FRONTEND_ORIGINS, allow_methods=["*"], allow_headers=["*"])


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10, description="number of articles retrieved")
    language: str | None = Field(default=None, pattern="^(fr|ar)$", description="restrict search to one language")


class Source(BaseModel):
    number: int
    reference: str
    doc_id: str
    article: int
    section: str | None = None
    language: str
    score: float
    text: str
    cited: bool


class AskResponse(BaseModel):
    answer: str | None
    sources: list[Source]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    # A plain "def" endpoint: FastAPI runs it in a thread, so slow calls do not block other requests.
    try:
        result = generate.answer_question(
            app.state.qdrant, app.state.embedder, app.state.llm,
            request.question.strip(), k=request.k, language=request.language, min_score=MIN_SCORE,
        )
    except Exception as error:  # Qdrant down, LLM key/quota problem, network...
        raise HTTPException(status_code=502, detail=f"{type(error).__name__}: {error}") from error
    sources = [
        Source(number=n, reference=h["reference"], doc_id=h["doc_id"], article=h["article"],
               section=h.get("section"), language=h["language"], score=round(h["score"], 3),
               text=h["text"], cited=n in result["cited"])
        for n, h in enumerate(result["sources"], start=1)
    ]
    return AskResponse(answer=result["answer"], sources=sources)