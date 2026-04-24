import io
import re
from contextlib import asynccontextmanager
from urllib.parse import urljoin, urlparse

import anthropic
import fitz  # PyMuPDF
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()

# ---------------------------------------------------------------------------
# Scraper config
# ---------------------------------------------------------------------------

BASE_URL = "https://bakalian.cs.umd.edu/cmsc330"
ALLOWED_DOMAIN = "bakalian.cs.umd.edu"
MAX_DEPTH = 2

# Populated at startup; tests may seed this directly via conftest.py
NOTES: dict[str, str] = {}

# ---------------------------------------------------------------------------
# Ingestion helpers
# ---------------------------------------------------------------------------


def clean_text(raw: str) -> str:
    """Collapse all whitespace runs to a single space."""
    return re.sub(r"\s+", " ", raw).strip()


def _extract_links(soup: BeautifulSoup, current_url: str, visited: set[str]) -> list[str]:
    links: list[str] = []
    for a in soup.find_all("a", href=True):
        href = urljoin(current_url, a["href"])
        parsed = urlparse(href)
        # Drop fragments so /page and /page#section are the same URL
        clean = parsed._replace(fragment="").geturl()
        if parsed.netloc == ALLOWED_DOMAIN and clean not in visited:
            links.append(clean)
    return links


def scrape_site() -> dict[str, str]:
    """BFS crawl of BASE_URL up to MAX_DEPTH; returns {url: clean_text}."""
    visited: set[str] = set()
    notes: dict[str, str] = {}
    queue: list[tuple[str, int]] = [(BASE_URL, 0)]

    session = requests.Session()
    session.headers["User-Agent"] = "TerpTutor/1.0"

    while queue:
        url, depth = queue.pop(0)
        if url in visited or depth > MAX_DEPTH:
            continue
        visited.add(url)

        try:
            if url.lower().endswith(".pdf"):
                resp = session.get(url, timeout=15)
                resp.raise_for_status()
                doc = fitz.open(stream=io.BytesIO(resp.content), filetype="pdf")
                text = clean_text(" ".join(page.get_text() for page in doc))
                doc.close()
            else:
                resp = session.get(url, timeout=10)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "head"]):
                    tag.decompose()
                text = clean_text(soup.get_text(separator=" "))

                if depth < MAX_DEPTH:
                    for link in _extract_links(soup, url, visited):
                        queue.append((link, depth + 1))

            if text:
                notes[url] = text
                print(f"[scraper] depth={depth} — {url} ({len(text)} chars)")

        except Exception as exc:
            print(f"[scraper] SKIP {url}: {exc}")

    return notes


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    global NOTES
    print(f"[startup] Crawling {BASE_URL} (max depth {MAX_DEPTH})…")
    NOTES = scrape_site()
    print(f"[startup] Done — {len(NOTES)} pages/PDFs indexed.")
    yield


app = FastAPI(title="TerpTutor API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

anthropic_client = anthropic.Anthropic()

# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------

STOP_WORDS: frozenset[str] = frozenset({
    "is", "the", "a", "an", "what", "how", "does", "do", "are", "in",
    "of", "to", "for", "and", "or", "it", "its", "be", "was", "by",
    "with", "that", "this", "can", "i", "me", "my", "you", "we", "at",
    "on", "from", "about", "which", "when", "where", "who", "why",
})


def retrieve(question: str) -> str:
    if not NOTES:
        return ""

    tokens = {
        w.strip("?.,!;:") for w in question.lower().split()
        if w.strip("?.,!;:") not in STOP_WORDS and len(w.strip("?.,!;:")) > 1
    }
    if not tokens:
        return ""

    scores: list[tuple[int, str]] = []
    for text in NOTES.values():
        haystack = text.lower()
        score = sum(1 for t in tokens if t in haystack)
        if score > 0:
            scores.append((score, text))

    scores.sort(key=lambda x: x[0], reverse=True)
    # Cap each chunk to stay within Claude's token budget
    top = [text[:3000] for _, text in scores[:2]]
    return "\n\n---\n\n".join(top)


# ---------------------------------------------------------------------------
# System prompt & endpoint
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are TerpTutor, a study assistant for CMSC330 at the University of Maryland.\n"
    "You ONLY answer questions using the context from the course materials provided below.\n"
    "If the context is empty or the question is not addressed by the context, "
    'respond with exactly: "This is not covered in the provided class materials."\n'
    "If the user's message looks like a homework question, a request for a final "
    "answer, a calculation, or asks you to write code as a solution, do NOT provide "
    "the answer. Instead, provide a conceptual hint only — explain the relevant "
    "concept without solving it."
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AskResponse(BaseModel):
    answer: str


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    context = retrieve(payload.question)
    context_block = context if context else "(none)"
    user_message = f"Context:\n{context_block}\n\nQuestion: {payload.question}"

    response = anthropic_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return AskResponse(answer=response.content[0].text)
