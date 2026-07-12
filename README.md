# TerpTutor

TerpTutor is an AI study assistant for the University of Maryland's CMSC330 course. It retrieves relevant material from public course resources and uses Claude to explain concepts in OCaml, Rust, automata, and programming language theory.

The product is intentionally designed for conceptual guidance. Its system prompt refuses code and homework solutions so students can learn the material without bypassing the work.

![TerpTutor chat interface with CMSC330 course modules and academic integrity guidance](docs/screenshots/terptutor-chat.png)

## What we built

- A React chat experience with course modules, loading feedback, keyboard submission, and backend error handling
- Markdown and KaTeX rendering for structured technical explanations and mathematical notation
- A FastAPI service that indexes public CMSC330 HTML pages and PDF slide decks at startup
- A weighted retrieval pipeline that prioritizes lecture slides over general course pages
- Anthropic API integration that grounds Claude's response in retrieved course context
- Academic-integrity guardrails in both the interface and the model system prompt
- Input validation, restricted local CORS origins, and automated API tests

## Retrieval workflow

```text
Public CMSC330 website
  |
  +--> Lecture slide discovery
  +--> Breadth-first page crawl
  +--> HTML and PDF text extraction
  |
  v
Weighted course content index
  |
  +--> Question tokenization
  +--> Stop-word removal
  +--> Keyword-based relevance scoring
  +--> Top 4 context chunks, up to 3,000 characters each
  |
  v
Claude response with academic-integrity instructions
```

Lecture slides receive a higher retrieval weight than general pages because they are usually the most direct source for a course concept. The final prompt combines the student's question, the retrieved context, and explicit instructions to teach the idea without producing assignment code.

## Engineering highlights

### Mixed-format ingestion

The backend handles both web pages and PDF lecture materials. Beautiful Soup extracts HTML content, while PyMuPDF processes course PDFs before the text is normalized into searchable chunks.

### Purpose-built safeguards

Questions are limited to 500 characters, empty submissions are rejected, CORS is restricted to local frontend origins, and the model is told not to provide code or homework solutions. The UI repeats that boundary so expectations are clear before a student submits a question.

### Technical response rendering

Claude responses can include headings, lists, inline code, fenced code blocks, and mathematical notation. React Markdown and KaTeX render those responses into readable study material rather than plain chat text.

## Technology stack

| Area | Technologies |
| --- | --- |
| Frontend | React 19, Vite, Tailwind CSS |
| Content rendering | React Markdown, KaTeX, Remark, Rehype |
| Backend | Python 3.13, FastAPI, Uvicorn |
| AI | Anthropic SDK |
| Retrieval | Requests, Beautiful Soup, PyMuPDF |
| Testing | pytest, HTTPX |

## Run locally

### Prerequisites

- Python 3.12 or 3.13
- Pipenv
- Node.js 20.19 or newer
- An Anthropic API key

### Install dependencies

```bash
make setup
```

Create a `.env` file in the repository root:

```env
ANTHROPIC_API_KEY=your_api_key_here
```

### Start the application

Run the backend:

```bash
make dev-backend
```

In a second terminal, run the frontend:

```bash
make dev-frontend
```

Open [http://localhost:5173](http://localhost:5173).

No private course files are required. The backend indexes public CMSC330 resources from the configured course website when it starts.

## Test and build

```bash
make test
make smoke
make build
```

The tests cover request validation, retrieval behavior, health checks, successful answers, and upstream Anthropic failures.

## Repository layout

```text
backend/
  main.py       Crawling, retrieval, prompt construction, and API routes

frontend/
  src/          React chat interface and styling

tests/          FastAPI and retrieval tests
Makefile        Setup, development, build, and test commands
```
