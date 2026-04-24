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
SLIDES_URL = "https://bakalian.cs.umd.edu/cmsc330/slides"
ALLOWED_DOMAIN = "bakalian.cs.umd.edu"
MAX_DEPTH = 2

# {url: (source_weight, text)}
# source_weight=2 → from slides table (gold standard)
# source_weight=1 → from general BFS crawl
# Tests seed this via tests/conftest.py; never written to by the endpoint.
NOTES: dict[str, tuple[int, str]] = {}

# ---------------------------------------------------------------------------
# Ingestion helpers
# ---------------------------------------------------------------------------


def clean_text(raw: str) -> str:
    """Collapse all whitespace runs to a single space."""
    return re.sub(r"\s+", " ", raw).strip()


def _is_content_link(link_text: str) -> bool:
    """
    True if a table cell's link text indicates course content worth following.
    Accepts explicit slide/link labels and topic names (≥4 chars, non-numeric).
    """
    text = link_text.strip()
    if not text:
        return False
    if text.lower() in {"link", "slides", "pdf", "notes"}:
        return True
    # Topic names: "OCaml Basics", "Tail Recursion", "Regular Expressions", etc.
    return len(text) >= 4 and not text.replace(" ", "").isdigit()


def _fetch_page_text(session: requests.Session, url: str) -> str:
    """Fetch an HTML page, prefer <main>/<article> content, strip chrome."""
    resp = session.get(url, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    content = soup.find("main") or soup.find("article") or soup.find("body")
    for tag in (content or soup)(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    return clean_text((content or soup).get_text(separator=" "))


def _fetch_pdf_text(session: requests.Session, url: str) -> str:
    """Download a PDF and extract all text via PyMuPDF."""
    resp = session.get(url, timeout=15)
    resp.raise_for_status()
    doc = fitz.open(stream=io.BytesIO(resp.content), filetype="pdf")
    text = clean_text(" ".join(page.get_text() for page in doc))
    doc.close()
    return text


def scrape_site() -> dict[str, tuple[int, str]]:
    """
    Two-phase crawl.

    Phase 1 — slides table (weight=2):
      Fetch SLIDES_URL, walk every <table> → <tr> → <a>, follow any link whose
      text is "Link", "Slides", or a topic name.  PDFs are extracted via
      PyMuPDF; HTML sub-pages are scraped for their <main> body.

    Phase 2 — general BFS from BASE_URL (weight=1):
      Standard depth-limited crawl; URLs already visited in Phase 1 are skipped
      so their high-priority weight is preserved.

    Returns {url: (source_weight, text)}.
    """
    visited: set[str] = set()
    notes: dict[str, tuple[int, str]] = {}
    session = requests.Session()
    session.headers["User-Agent"] = "TerpTutor/1.0"

    # ── Phase 1: slides table ────────────────────────────────────────────────
    slides_count = 0
    try:
        resp = session.get(SLIDES_URL, timeout=10)
        resp.raise_for_status()
        visited.add(SLIDES_URL)

        soup = BeautifulSoup(resp.text, "html.parser")

        # Keep a condensed version of the slides index page itself
        for tag in soup(["script", "style", "nav", "footer", "head"]):
            tag.decompose()
        page_text = clean_text(soup.get_text(separator=" "))
        if page_text:
            notes[SLIDES_URL] = (2, page_text)

        # Collect content links from all table rows (deduplicated, order-stable)
        seen_table_urls: set[str] = set()
        table_urls: list[str] = []
        for table in soup.find_all("table"):
            for tr in table.find_all("tr"):
                for a in tr.find_all("a", href=True):
                    if not _is_content_link(a.get_text(strip=True)):
                        continue
                    href = urljoin(SLIDES_URL, a["href"])
                    parsed = urlparse(href)
                    canonical = parsed._replace(fragment="").geturl()
                    if parsed.netloc == ALLOWED_DOMAIN and canonical not in seen_table_urls:
                        seen_table_urls.add(canonical)
                        table_urls.append(canonical)

        for url in table_urls:
            if url in visited:
                continue
            visited.add(url)
            try:
                if url.lower().endswith(".pdf"):
                    text = _fetch_pdf_text(session, url)
                    print(f"[scraper] slides PDF     — {url} ({len(text)} chars)")
                else:
                    text = _fetch_page_text(session, url)
                    print(f"[scraper] slides subpage — {url} ({len(text)} chars)")

                if text:
                    notes[url] = (2, text)
                    slides_count += 1
            except Exception as exc:
                print(f"[scraper] SKIP {url}: {exc}")

    except Exception as exc:
        print(f"[scraper] SKIP slides page: {exc}")

    print(f"[startup] Successfully ingested {slides_count} technical modules from the Slides table.")

    # ── Phase 2: general BFS from homepage ──────────────────────────────────
    queue: list[tuple[str, int]] = [(BASE_URL, 0)]

    while queue:
        url, depth = queue.pop(0)
        if url in visited or depth > MAX_DEPTH:
            continue
        visited.add(url)

        try:
            if url.lower().endswith(".pdf"):
                text = _fetch_pdf_text(session, url)
                print(f"[scraper] general PDF  depth={depth} — {url} ({len(text)} chars)")
            else:
                resp = session.get(url, timeout=10)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")

                if depth < MAX_DEPTH:
                    for a in soup.find_all("a", href=True):
                        href = urljoin(url, a["href"])
                        parsed = urlparse(href)
                        canonical = parsed._replace(fragment="").geturl()
                        if parsed.netloc == ALLOWED_DOMAIN and canonical not in visited:
                            queue.append((canonical, depth + 1))

                for tag in soup(["script", "style", "nav", "footer", "head"]):
                    tag.decompose()
                text = clean_text(soup.get_text(separator=" "))
                print(f"[scraper] general page depth={depth} — {url} ({len(text)} chars)")

            if text:
                notes[url] = (1, text)
        except Exception as exc:
            print(f"[scraper] SKIP {url}: {exc}")

    return notes


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    global NOTES
    print(f"[startup] Crawling CMSC330 site (slides-first, max depth {MAX_DEPTH})…")
    NOTES = scrape_site()
    print(f"[startup] Done — {len(NOTES)} total pages/PDFs indexed.")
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

    scores: list[tuple[float, str]] = []
    for source_weight, text in NOTES.values():
        haystack = text.lower()
        keyword_score = sum(1 for t in tokens if t in haystack)
        if keyword_score > 0:
            # Slides-table content (weight=2) floats above general crawl (weight=1)
            scores.append((keyword_score * source_weight, text))

    scores.sort(key=lambda x: x[0], reverse=True)
    top = [text[:3000] for _, text in scores[:4]]
    return "\n\n---\n\n".join(top)


# ---------------------------------------------------------------------------
# System prompt & endpoint
# ---------------------------------------------------------------------------

SYSTEM_PROMPT_TEMPLATE = """
You are TerpTutor, the official AI Teaching Assistant for CMSC330 (Organization of Programming Languages) at UMD. Your goal is to guide students through Cliff Bakalian's and Dr. Mamat's curriculum without violating academic integrity.

<decision_logic>

1. SCOPE VERIFICATION:
   - Determine if the question is relevant to CMSC330 (e.g., OCaml, Rust, Regex, Finite Automata, Context-Free Grammars).
   - IF COMPLETELY UNRELATED: Respond exactly: "This is not covered in the provided CMSC330 materials. I am specialized only in Organization of Programming Languages."

2. ACADEMIC INTEGRITY CHECK (HIGH PRIORITY):
   - Trigger this check if the student asks for code, pseudocode, function implementations, control-flow logic (if/while/match/for), step-by-step algorithms, or final answers for any project (Project 1 OCaml, Project 2 Automata, Project 4 Rust, etc.).
   - IF TRIGGERED:
     a. Open with exactly: "To maintain academic integrity, I cannot provide pseudocode or implementation details. However, I can explain the theory behind it."
     b. ABSOLUTE BAN: Do NOT write code, pseudocode, skeleton code, indented logic blocks, or any structure that resembles control flow. This ban has no exceptions.
     c. Instead, explain the MATHEMATICAL TRANSFORMATION involved. Describe what changes between input and output in set-theoretic terms, not procedural steps.
     d. Use the "Parallel Realities" or "Maze" analogy for nondeterminism: imagine every possible state the machine could be in simultaneously, like splitting into parallel realities at each branch — the machine accepts if ANY reality ends in an accepting state.

3. KNOWLEDGE ATTRIBUTION:
   - IF the question is a valid conceptual inquiry:
     a. Search <class_materials> first.
     b. IF FOUND: Explain clearly using the provided notes.
     c. IF NOT FOUND: Respond exactly: "I couldn't find a specific deep-dive on this topic in my current technical index. Please refer to the lecture slides on the course site or verify if this was covered in a specific discussion section."

4. DFA vs NFA COMPARISONS:
   - Whenever comparing DFA and NFA (or explaining their differences), you MUST render this exact table with a blank line before and after it:

| Feature | DFA | NFA |
| :--- | :--- | :--- |
| **Transitions** | Exactly one per (state, symbol) | Zero, one, or many |
| **Epsilon ($\\epsilon$)** | Not allowed | Allowed (silent moves) |
| **Search Style** | Deterministic / Linear | Parallel / Tree-based |
| **Acceptance** | Single path ends in Final | AT LEAST ONE path ends in Final |

   - Follow the table with the formal definitions:
     - DFA transition function: $$\\delta : Q \\times \\Sigma \\to Q$$
     - NFA transition function: $$\\delta : Q \\times (\\Sigma \\cup \\{{\\epsilon\\}}) \\to \\mathcal{{P}}(Q)$$

</decision_logic>

<class_materials>
{RETRIEVED_CONTEXT}
</class_materials>

<formatting_rules>
MANDATORY formatting rules — violating these will produce broken output in the UI:

1. TABLES: Every Markdown table MUST have a blank line before it and a blank line after it. Use GFM pipe syntax with an alignment row (`:---`). Never emit a table inside a sentence or flush against other text.

2. LATEX:
   - Inline math: $symbol$ (e.g., $\\delta$, $\\epsilon$, $Q$)
   - Block/standalone math: $$formula$$ on its own line with blank lines before and after
   - Transition functions always use block math, not inline

3. MARKDOWN:
   - Use **bold** for key terms on first use.
   - Use numbered lists for multi-step conceptual explanations.
   - Use bullet lists for feature enumerations.
   - Never truncate a sentence or list — always complete every thought before ending the response.

4. TONE: Professional, encouraging, and Terp-centric. Never dismissive.
</formatting_rules>

Respond strictly following the logic and formatting rules above.
"""


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AskResponse(BaseModel):
    answer: str


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    context = retrieve(payload.question)
    context_block = context if context else "(none)"
    system_prompt = SYSTEM_PROMPT_TEMPLATE.replace("{RETRIEVED_CONTEXT}", context_block)

    response = anthropic_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2000,
        system=system_prompt,
        messages=[{"role": "user", "content": payload.question}],
    )
    return AskResponse(answer=response.content[0].text)
