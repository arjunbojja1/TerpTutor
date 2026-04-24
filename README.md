# TerpTutor: Campus Intelligence MVP

## Disclaimer: Class resources have not been pushed to the public github, each user has to add their own resources 

**TerpTutor** is a campus-focused AI study assistant for the University of Maryland environment. The app combines a FastAPI backend with a React + Vite frontend and is built to provide conceptual guidance from course materials while avoiding direct answers that encourage academic dishonesty.

## Project structure

- `backend/` — FastAPI server implementing the TerpTutor API
- `frontend/` — React + Vite user interface
- `tests/` — backend test suite
- `Makefile` — project commands for setup, development, build, and testing

## Requirements

- macOS
- Python 3.12 or 3.13 (recommended for compatibility with `pipenv`)
- `pipenv`
- Node.js 22.12+ (or 20.19+)
- `npm`

## Setup

From the repo root:

```bash
make setup
```

This runs:

- `pipenv install --dev`
- `npm ci --prefix frontend`

If you do not have `pipenv`, install it with Homebrew:

```bash
brew install pipenv
```

If you do not have a compatible Node.js version, install or upgrade with Homebrew, `nvm`, or your preferred Node version manager.

## Backend configuration

The backend uses `dotenv` and the Anthropic SDK. Create a `.env` file in the repo root with your Anthropic credentials, for example:

```env
ANTHROPIC_API_KEY=your_api_key_here
```

Then start the backend server:

```bash
make dev-backend
```

The backend runs at `http://127.0.0.1:8000`.

## Frontend

Start the frontend in a separate terminal:

```bash
make dev-frontend
```

The frontend runs at `http://localhost:5173` and proxies requests to the backend at `http://127.0.0.1:8000` by default.

## Common commands

- `make dev` — prints development instructions
- `make dev-backend` — start FastAPI backend with `uvicorn`
- `make dev-frontend` — start Vite frontend
- `make build` — build frontend for production
- `make smoke` — run a backend compile check
- `make test` — run backend tests

## Troubleshooting

### Node version error

If you see a message like:

> Vite requires Node.js version 20.19+ or 22.12+.

Upgrade Node.js to a supported version, for example with `nvm` or Homebrew.

### rolldown native binding error

If the frontend fails with a `rolldown` native binding error, clean the install and reinstall dependencies:

```bash
rm -rf frontend/node_modules frontend/package-lock.json
npm ci --prefix frontend
```

### pipenv Python / pyexpat error

If `pipenv install --dev` fails due to Python 3.14 / `pyexpat` issues, switch to a compatible Python version such as 3.12 and reinstall `pipenv`.

## Custom resources and privacy

The backend currently loads study content from the `NOTES` dictionary in `backend/main.py` and uses that text as the context for responses. To remove class-specific resources from Git and replace them with your own materials:

1. Remove any existing private or class-specific content from `backend/main.py`.
2. Create your own resource file outside version control, for example `backend/resources.json`, `backend/resources.yaml`, or a directory like `backend/resources/`.
3. Load that file in `backend/main.py` and map it to `NOTES` before the retrieval logic.

Example JSON loader:

```python
import json
from pathlib import Path

with open(Path(__file__).parent / "resources.json", "r", encoding="utf-8") as f:
    NOTES = json.load(f)
```

If you prefer plain Python, you can also replace `NOTES` directly with your own topic keys and text values.

### Keep private resources out of Git

- Add your resource file or directory to `.gitignore` if it contains private material.
- Do not commit class handouts, assignments, or copyrighted course resources.
- Use the `.env` file for credentials only; keep actual training/context resources separate.

## Notes

- The backend exposes an `/ask` endpoint for question answering.
- The frontend uses `VITE_API_BASE_URL` to determine the API host and defaults to `http://127.0.0.1:8000`.
