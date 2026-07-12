# TerpTutor

TerpTutor is a full-stack AI study assistant for the University of Maryland's CMSC330 course. It retrieves relevant material from public course resources and asks Claude to explain concepts in OCaml, Rust, automata, and programming language theory.

**TerpTutor was developed as a group project.** This repository represents the team's shared design and implementation work. Descriptions below therefore use collective or neutral language and do not attribute the complete system to any one contributor.

[![CI](https://github.com/arjunbojja1/TerpTutor/actions/workflows/ci.yml/badge.svg)](https://github.com/arjunbojja1/TerpTutor/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![React](https://img.shields.io/badge/React-19-61DAFB)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![License](https://img.shields.io/badge/license-MIT-green)

## Application

![TerpTutor chat interface with CMSC330 course modules and academic integrity guidance](docs/screenshots/terptutor-chat.png)

## What This Demonstrates

- Mixed-format ingestion from public HTML pages and PDF lecture materials
- A slides-first, depth-limited crawler with transparent weighted keyword retrieval
- Retrieval-grounded Claude requests without embeddings or a vector database
- Prompt-level scope, attribution, formatting, and academic-integrity rules
- A Pydantic-validated FastAPI API and React 19 chat with Markdown and KaTeX
- Local-origin CORS, bounded input, mocked tests, and CI checks

---

## Architecture

```text
Public CMSC330 site (bakalian.cs.umd.edu)
       |
       +--> Slides table discovery --> HTML and PDF extraction --> weight 2
       |
       +--> Homepage BFS, depth 0..2 --> HTML and PDF extraction --> weight 1
       |
       v
In-memory NOTES index: {source URL: (source weight, cleaned text)}
       |
       | keyword scoring, top 4 sources, first 3,000 chars each
       v
FastAPI POST /ask
       |
       +--> Pydantic validation: question length 1..500
       +--> system prompt + retrieved <class_materials>
       +--> Anthropic Messages API
       |      model: claude-haiku-4-5-20251001
       |      max_tokens: 2000
       v
JSON {"answer": "..."}
       |
       v
React chat --> React Markdown --> remark-math --> rehype-katex
```

The backend owns ingestion through generation; the browser owns chat state and presentation. There is no database, account system, embedding model, or vector index.

## Technology Stack

| Area | Technologies |
| --- | --- |
| Frontend | React 19, Vite 8, Tailwind CSS 4 |
| Rendering | React Markdown, Remark Math, Rehype KaTeX, KaTeX |
| Backend | Python 3.13, FastAPI, Pydantic, Uvicorn |
| Model API | Anthropic Python SDK |
| Ingestion | Requests, Beautiful Soup, PyMuPDF |
| Testing and tools | pytest, HTTPX, Make, Pipenv, npm, GitHub Actions |

---

## Content Ingestion

Startup builds the in-memory `NOTES` index.

### Stage 1: slides-first discovery

1. Request `/cmsc330/slides` with a 10-second timeout and `TerpTutor/1.0` user agent.
2. Clean and retain the slides index, then inspect links in all table rows.
3. Accept `link`, `slides`, `pdf`, and `notes` labels plus nonnumeric topic labels at least four characters long.
4. Remove fragments, deduplicate in order, and follow only `bakalian.cs.umd.edu`.
5. Parse PDFs page by page with PyMuPDF using a 15-second download timeout. Extract `main`, `article`, or `body` from HTML with a 10-second timeout.

The slides index and extracted slide sources receive weight `2`.

### Stage 2: general breadth-first crawl

Starting at `/cmsc330`, a breadth-first queue follows same-domain links through `MAX_DEPTH = 2`. URLs visited by the slides stage are skipped, preserving their higher weight. Nonempty general sources receive weight `1`.

Both stages remove page chrome and collapse whitespace. Each URL maps to one body. Crawling completes before requests are served.

## Retrieval and Scoring

Retrieval lowercases and whitespace-splits the question, strips `?.,!;:` from token ends, removes a fixed stop-word set and one-character tokens, then deduplicates the remainder. Each source gains one point per distinct token found as a substring. Its score is multiplied by weight `2` for slides material or `1` for the general crawl.

Zero-score sources are discarded. The backend selects the top `4`, takes the first `3,000` characters from each, and joins them with Markdown separators.

In compact form:

```text
score(source, question) =
  count(distinct filtered question tokens found in source text)
  * source_weight
```

This is keyword ranking, not vector search, and no embeddings are created. There is no term-frequency calculation, overlapping chunking, secondary reranker, or citation attachment. Empty notes, tokens, or matches produce an empty string.

## Prompt and Guardrail Behavior

The endpoint inserts retrieved text inside `<class_materials>` in a fixed system prompt, using `(none)` when retrieval is empty. The unmodified question is the sole user message. The prompt tells the model to:

- Stay within CMSC330 topics and use an exact out-of-scope response for completely unrelated questions.
- Search supplied material first and use a prescribed fallback when it lacks a deep dive.
- Refuse requests for code, pseudocode, implementations, control-flow logic, step-by-step algorithms, or final project answers.
- Open refusals with a prescribed sentence, then explain theory or mathematical transformations.
- Use a required nondeterminism analogy and fixed DFA/NFA table and formulas.
- Follow Markdown, math, list, table, tone, and completion rules designed for the UI.

These are model instructions, not deterministic moderation. The server does not inspect generated answers, so compliance is not guaranteed. The UI repeats the conceptual-guidance boundary.

---

## User Walkthrough

1. Start both services and open `http://localhost:5173`.
2. Expand the static OCaml, Rust, or Automata sections for example topics.
3. Enter a conceptual question and click **Send** or press Enter. Shift+Enter adds a newline.
4. The question appears immediately. Input is disabled and loading dots display.
5. The response is rendered as Markdown and KaTeX, and the view scrolls down.

Refreshing clears the in-memory conversation. The `AI Online` label is presentational, not a health probe.

## Request Lifecycle

```text
User submits text
  -> browser trims text; empty or concurrent submissions are ignored
  -> POST http://127.0.0.1:8000/ask with {"question": "..."}
  -> Pydantic enforces 1 to 500 characters
  -> retrieve() ranks the in-memory public course text
  -> retrieved context enters the system prompt
  -> Anthropic returns response.content[0].text
  -> FastAPI returns AskResponse; React renders the answer
```

The frontend uses a fixed backend URL; its scaffolded `VITE_API_BASE_URL` helper is unused.

## API Reference

### `POST /ask`

Request:

```json
{
  "question": "How do DFAs and NFAs differ?"
}
```

`question` is required and accepts 1 to 500 characters. Invalid requests return HTTP 422.

Successful response:

```json
{
  "answer": "Model-generated conceptual explanation"
}
```

The server fixes the model to `claude-haiku-4-5-20251001` and `max_tokens=2000`; clients cannot set model parameters. FastAPI exposes `/openapi.json` and `/docs`. There is no `/health`, auth, history, or ingestion administration route.

### Browser access policy

CORS permits credentials, methods, and headers from `http://localhost:5173` and `http://127.0.0.1:5173`. This browser policy is not authentication.

---

## Prerequisites

- Python `3.13` and Pipenv
- Node.js `20.19+` or `22.12+`, npm, and make
- An Anthropic API key
- Network access to the Anthropic API and `bakalian.cs.umd.edu`

## Setup and Local Development

```bash
git clone https://github.com/arjunbojja1/TerpTutor.git
cd TerpTutor
make setup
```

Create a root `.env`:

```env
ANTHROPIC_API_KEY=your_api_key_here
```

The current `.env.example` does not include this required key. Start the services in separate terminals:

```bash
make dev-backend
# second terminal
make dev-frontend
```

Backend startup crawls before Uvicorn is ready at port 8000. Open [http://localhost:5173](http://localhost:5173).

## Content Source and Privacy Boundaries

- Context comes from public pages and PDFs under `bakalian.cs.umd.edu/cmsc330`; private course files are not required.
- Extracted content and browser chat are memory-only and reset after restart or refresh.
- Each submitted question and the selected course excerpts are sent to Anthropic to generate a response.
- There are no accounts, access controls, consent flow, database, analytics, or audit log.
- Process output includes crawl URLs, sizes, counts, and errors, but application code does not intentionally log questions.

Deployments must evaluate upstream terms, Anthropic data practices, institutional policy, and needed controls.

## Failure Behavior

- A failed slides index is logged and the general crawl proceeds. Failed sources are skipped.
- With no retry, cache, or persisted fallback, startup can produce a partial or empty index.
- No retrieval match inserts `(none)` so the prompt can select its fallback.
- Missing or invalid Anthropic configuration can prevent backend initialization or model access.
- Uncaught Anthropic failures or response-shape errors produce a server error.
- The browser shows its error message when fetch or parsing throws, but does not check non-2xx status explicitly.
- The UI blocks a second local submission while loading. The backend has no model timeout, queue, or rate limit.

## Testing and Verification

Run the backend test suite:

```bash
make test
```

Tests seed static weighted `NOTES` and mock Anthropic, avoiding network calls. Coverage areas include matching, misses, stop words, punctuation, multiple sources, response serialization, length validation, context injection, bare user-message preservation, and `(none)` fallback insertion.

Additional repository checks:

```bash
make smoke   # compile backend Python files
make lint    # run ESLint across the frontend
make build   # create the Vite production build
```

CI runs frontend install, lint, and build plus backend install and compile. It does not run pytest; no frontend test runner or coverage threshold is configured.

## Operational Boundaries

- Each process keeps separate in-memory state; every restart performs a fresh synchronous crawl.
- Whole-document substring ranking can produce accidental matches, misses synonyms, and sends only source prefixes.
- Answers have no citations or selected-URL metadata.
- There is no cache, cross-turn model memory, streaming, feedback store, or admin dashboard.
- Prompt bounds are four 3,000-character source prefixes and a 500-character question.
- CORS is configured only for local Vite origins. Production origins require a code or configuration change.
- The API has no authentication, authorization, rate limiting, or abuse controls.
- The static module list can differ from successfully ingested content.
- Guardrails are guidance, not guarantees or substitutes for course policy.

---

## Project Structure

```text
TerpTutor/
|-- .github/
|   `-- workflows/
|       `-- ci.yml             Frontend lint/build and backend compile jobs
|-- backend/
|   `-- main.py                Crawl, extraction, retrieval, prompt, and /ask API
|-- docs/
|   `-- screenshots/
|       `-- terptutor-chat.png Real application screenshot used above
|-- frontend/
|   |-- src/
|   |   |-- api/
|   |   |   `-- client.js      Vite API helper scaffold, not used by current chat
|   |   |-- App.jsx            Module panel, chat state, request flow, rendering
|   |   |-- App.css            Template component styles, not imported by App
|   |   |-- index.css          Tailwind import and root layout
|   |   `-- main.jsx           React root and StrictMode entry point
|   |-- eslint.config.js       Browser JSX and React Hooks lint rules
|   |-- index.html             Vite HTML entry
|   |-- package.json           Frontend scripts and dependency declarations
|   |-- package-lock.json      Locked npm dependency graph
|   `-- vite.config.js         React and Tailwind Vite plugins
|-- tests/
|   |-- conftest.py            Static weighted NOTES fixture
|   `-- test_main.py           Retrieval and /ask endpoint tests
|-- .env.example               Shared project metadata example
|-- .gitignore                 Python, environment, and tool exclusions
|-- LICENSE                    MIT license
|-- Makefile                   Setup, development, lint, build, smoke, and test
|-- Pipfile                    Python 3.13 runtime and development dependencies
|-- Pipfile.lock               Locked Python dependency graph
|-- pytest.ini                 Test path and Python import-path configuration
`-- README.md                  Project documentation
```

## License

This project is available under the [MIT License](LICENSE).
