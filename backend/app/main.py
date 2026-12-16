"""Week 2: the Mizen web API.

Run from the repo root (Qdrant running, index.py already executed, key in .env):
    uvicorn main:app --reload --app-dir backend/app
Then open http://localhost:8000/docs to try it, or:
    curl -X POST http://localhost:8000/ask -H "Content-Type: application/json" \
         -d '{"question": "Un étranger peut-il transférer ses capitaux ?"}'
"""

import os
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate  # noqa: E402  (also loads .env)
from search import DEFAULT_MODEL, connect, load_model  # noqa: E402

MIN_SCORE = float(os.getenv("MIZEN_MIN_SCORE", "0"))  # drop weak chunks before calling the LLM
FRONTEND_ORIGINS = [o.strip() for o in os.getenv("MIZEN_CORS_ORIGINS", "http://localhost:4200").split(",") if o.strip()]

# Protection for a public deployment: every /ask costs money (LLM call), so limit it.
RATE_PER_MINUTE = int(os.getenv("MIZEN_RATE_PER_MINUTE", "5"))   # per visitor (IP address)
DAILY_LIMIT = int(os.getenv("MIZEN_DAILY_LIMIT", "300"))         # all visitors together; 0 = no limit
TRUST_PROXY = os.getenv("MIZEN_TRUST_PROXY", "0") == "1"         # read the visitor IP from X-Forwarded-For


class RateLimiter:
    """In-memory limits: at most `per_minute` requests per visitor per minute, and `daily` in total per day.
    Simple and enough for one server process; it resets when the server restarts."""

    def __init__(self, per_minute: int, daily: int, clock=time.monotonic, today=date.today):
        self.per_minute, self.daily, self.clock, self.today = per_minute, daily, clock, today
        self.recent: dict[str, deque] = defaultdict(deque)
        self.day, self.count = today(), 0
        self.lock = threading.Lock()

    def check(self, visitor: str) -> str | None:
        """None if the request may go ahead, otherwise the reason it is refused."""
        with self.lock:
            now = self.clock()
            if self.today() != self.day:
                self.day, self.count = self.today(), 0
            if self.daily and self.count >= self.daily:
                return "daily"
            window = self.recent[visitor]
            while window and now - window[0] > 60:
                window.popleft()
            if self.per_minute and len(window) >= self.per_minute:
                return "minute"
            window.append(now)
            self.count += 1
            if len(self.recent) > 10_000:  # forget visitors who have been quiet for a minute
                for key in [k for k, w in self.recent.items() if not w or now - w[-1] > 60]:
                    del self.recent[key]
            return None


limiter = RateLimiter(RATE_PER_MINUTE, DAILY_LIMIT)


def visitor_id(http_request: Request) -> str:
    if TRUST_PROXY:
        forwarded = http_request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return http_request.client.host if http_request.client else "unknown"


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
def ask(request: AskRequest, http_request: Request):
    # A plain "def" endpoint: FastAPI runs it in a thread, so slow calls do not block other requests.
    refused = limiter.check(visitor_id(http_request))
    if refused == "minute":
        raise HTTPException(status_code=429, detail="Too many questions, wait a minute.", headers={"Retry-After": "60"})
    if refused == "daily":
        raise HTTPException(status_code=429, detail="The daily limit of the demo is reached, try again tomorrow.")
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