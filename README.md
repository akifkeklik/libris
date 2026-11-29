<div align="center">

<img src="web/public/icon-192.png" alt="Libris logo" width="72" />

# Libris

**Read it once. Remember it for good.**

[![CI](https://github.com/akifkeklik/libris/actions/workflows/ci_cd.yml/badge.svg)](https://github.com/akifkeklik/libris/actions/workflows/ci_cd.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[**Live demo**](https://libris-pink.vercel.app) · [Architecture](docs/ARCHITECTURE.md) · [Article: how RAG works (Turkish)](https://medium.com/@akifkeklik/rag-sistemleri-ger%C3%A7ekte-nas%C4%B1l-%C3%A7al%C4%B1%C5%9F%C4%B1r-5b7fb0436d14)

<img src="docs/screenshots/home-desktop.png" alt="Libris home page" width="100%" />

</div>

You save a takeaway from a book (or import Kindle, Readwise and Goodreads highlights). Gemini turns it into one recall question, and the card comes back on a spaced schedule of 1 → 3 → 7 → 14 → 30 days. **Ask AI** answers questions about books only from the real catalogue of about 6,400 books.

**Stack:** Next.js 16 · Flask 3 (Python 3.12) · Supabase (PostgreSQL 16, RLS, pgvector) · Gemini · Vercel + Render

## Architecture

```mermaid
flowchart LR
    WEB["Next.js · PWA"] -- "JWT" --> R["Flask routes"] --> UC["Use cases"] --> D["Domain & ports"]
    A["Adapters"] -. implement .-> D
    A --> DB[("Supabase · RLS · pgvector")]
    A --> AI["Gemini"]
    CRON["Reminder worker"] -- "least-privilege role" --> DB
```

Use cases depend only on ports, never on Supabase or Gemini directly, so the whole app also runs offline with in-memory adapters.

## Decisions worth reading

- **Grounded answers.** Ask AI retrieves the five closest books with pgvector and turns limits like "under 300 pages" into hard filters. If the answer cites a book outside that set, it falls back to plain catalogue results instead of making things up.
- **No filler cards.** When the AI budget runs out, a note waits for a real question instead of getting a placeholder, and saving never fails because of the model.
- **Isolation in the database.** Every reader table uses row-level security, checked by SQL tests that act as two different readers. The reminder worker's role can't read notes or cards.
- **A "flaky" test that was a real bug.** Two simultaneous chats on a threaded server could corrupt a shared data frame. [The story and the fix](docs/engineering/PHASE_4_REPORT.md).

## Run locally

Requires Python 3.12, Node.js 22 and a Supabase project. A Gemini key is optional; without one, AI features use their fallbacks.

```bash
cp backend/.env.example .env && cp web/.env.example web/.env.local   # then fill them in
pip install -r backend/requirements-test.txt && python -m backend.app  # API  → :5000
cd web && npm ci && npm run dev                                         # web  → :3000
```

Apply the SQL migrations in `backend/scripts/` in order ([guide](docs/supabase_setup.md)).

## Tests

```bash
PYTHONPATH=. python -m pytest backend/tests/
cd web && npm test && npm run test:e2e
```

About 1,290 backend tests, 290 web unit tests and 89 browser tests run in CI on every pull request.

## Status

Live: catalogue, search, Ask AI, saving notes, six languages. Built but switched off: reminders, FSRS scheduling, Google sign-in. The API runs on a free tier, so the first request after an idle period can take up to a minute.

More in [docs/](docs/README.md) · [MIT](LICENSE)
