<div align="center">

<img src="web/public/icon-192.png" alt="Libris logo" width="84" />

# Libris — AI Recall Questions & Spaced Review for Readers

**Read it once. Remember it for good.**

A reading companion that turns what you highlight into questions, and asks them again right before you would forget.

[![CI](https://github.com/akifkeklik/libris/actions/workflows/ci_cd.yml/badge.svg)](https://github.com/akifkeklik/libris/actions/workflows/ci_cd.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-16.4-black?logo=next.js)](https://nextjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

[**Live demo**](https://libris-pink.vercel.app) · [Architecture](docs/ARCHITECTURE.md) · [Product brief](docs/PRODUCT.md) · [Engineering handover](docs/engineering/FINAL_ENGINEERING_HANDOVER.md) · [Article: how RAG works (Turkish)](https://medium.com/@akifkeklik/rag-sistemleri-ger%C3%A7ekte-nas%C4%B1l-%C3%A7al%C4%B1%C5%9F%C4%B1r-5b7fb0436d14)

<img src="docs/screenshots/home-desktop.png" alt="Libris home page in the dark theme" width="100%" />

</div>

> **Project:** Libris, a full-stack product with AI features
> **Developer:** [Akif Keklik](https://github.com/akifkeklik)
> **Live demo:** https://libris-pink.vercel.app
> **Repo:** https://github.com/akifkeklik/libris

Libris is a **reading companion** built with **Next.js** and **Flask** on **Supabase**. You save a takeaway from a book in your own words, or import the highlights you already have, and **Gemini** turns each one into a **recall question**. Cards come back on a **spaced-repetition schedule** (1 → 3 → 7 → 14 → 30 days), with an optional daily reminder. An **Ask AI** assistant answers questions about books using only the real catalogue (**pgvector** retrieval plus Gemini), and falls back to plain catalogue results instead of making things up.

---

## At a glance

- Capture: **save a takeaway** or **import** Kindle, Readwise and Goodreads files
- Recall: **one AI question per takeaway**; your own words are the answer
- Review: **five fixed stages** by default, **FSRS** behind a feature flag
- Discovery: **about 6,400 books**, similar-book suggestions, **grounded Ask AI**
- Privacy: **row-level security** per reader, full export, self-service deletion
- Quality: **1,290+ backend tests, ~290 web unit tests, 89 browser tests** on every pull request

---

## Why

Most of what we read is gone within weeks. Flashcard apps fix that, but only if you write every card by hand. Libris makes reviewing a by-product of reading: save one idea in your own words, or import the highlights you already have, and the questions take care of themselves.

| 1. Capture | 2. Recall | 3. Return |
|---|---|---|
| Save a takeaway from a book page, or import Kindle, Readwise and Goodreads files. | Gemini turns each takeaway into one question; your own words are the answer. | Cards come back on a spaced schedule, with a daily reminder at your hour. |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/review-desktop.png" alt="Review page with a revealed answer and the remembered and struggled buttons" /><br /><b>Review.</b> Answer first, then reveal. Edit a card, ask for a new question, or report a bad one.</td>
<td width="50%"><img src="docs/screenshots/import-desktop.png" alt="Import page with highlights waiting for approval" /><br /><b>Import.</b> Highlights wait in a queue; nothing is added until you approve it.</td>
</tr>
<tr>
<td><img src="docs/screenshots/book-desktop.png" alt="Book page of 1984 with the Save a takeaway button" /><br /><b>Book page.</b> Save a takeaway, track your status, find similar books.</td>
<td><img src="docs/screenshots/reminders-desktop.png" alt="Reminder and review settings" /><br /><b>Reminders.</b> Your time, your time zone, quiet days, at most one a day.</td>
</tr>
</table>

<div align="center">
<img src="docs/screenshots/home-web-phone.png" alt="Home page on a phone" width="31%" />
<img src="docs/screenshots/review-web-phone.png" alt="Review cards on a phone" width="31%" />
<img src="docs/screenshots/import-web-phone.png" alt="Import queue on a phone" width="31%" />
<br />
<sub>One responsive web app, installable as a PWA. Screenshots show the real app running locally with demo data; Frankenstein and Moby-Dick quotes are public domain.</sub>
</div>

---

## Tech stack

| Area | Technologies |
|---|---|
| Web | Next.js 16, React 19, TypeScript, Tailwind CSS 4 |
| Backend | Python 3.12, Flask 3, scikit-learn, pandas |
| Data | Supabase Auth, PostgreSQL 16, row-level security, pgvector |
| AI | Google Gemini over REST, py-fsrs |
| Delivery | Vercel, Render, GitHub Actions, Docker |

---

## Core features

### 1) Recall questions
- Each takeaway gets **one AI-written question** that the takeaway itself answers, in the same language as the note.
- The note is passed to the model strictly as content, never as instructions.
- Model calls are capped per request. When the AI budget is spent, the note **waits for a real question** instead of getting a generic placeholder card, and saving never fails because of the model.

### 2) Spaced repetition
- Default policy: **fixed stages of 1, 3, 7, 14 and 30 days**.
- [FSRS](https://github.com/open-spaced-repetition/py-fsrs) with a target-recall setting is available behind `FSRS_ENABLED`.

### 3) Imports
- **Kindle** (clippings in 8 label languages), **Readwise** and **Goodreads** files, and a PWA share target.
- Source-independent de-duplication and conservative book matching.
- Imported highlights wait in an **approval queue**; nothing becomes a card until you approve it.

### 4) Reminders
- A daily **e-mail or Web Push** at your own hour, in your time zone, with quiet days.
- **Idempotent per reader and day** (at most one a day) and one-click unsubscribe.

### 5) Discovery and Ask AI
- About **6,400 books**, search and **TF-IDF similar books**.
- **Ask AI** answers from the catalogue only (pgvector + Gemini). See the pipeline below.

### 6) Your data
- Full data export, **Anki `.apkg` export** and self-service account deletion.

### 7) Accessible and multilingual
- **Six languages**, keyboard-first controls.
- **Nine colour themes** in light and dark; every combination is checked for **WCAG AA** contrast.

---

## Architecture

```mermaid
flowchart LR
    subgraph Client
        WEB["Next.js 16 · React 19<br/>PWA"]
    end
    subgraph API["Flask API · Python 3.12"]
        R["Routes"] --> UC["Use cases"] --> D["Domain & ports"]
        A["Adapters"] -. implement .-> D
    end
    WEB -- "server actions · JWT" --> R
    A --> DB[("Supabase<br/>Auth · PostgreSQL · RLS · pgvector")]
    A --> AI["Gemini REST API"]
    CRON["GitHub Actions<br/>reminder worker"] -- "least-privilege role" --> DB
    CRON --> MAIL["Resend · Web Push"]
```

Dependencies point inwards: use cases know ports, never Supabase or Gemini. That is why the whole app also runs offline with in-memory adapters, which is how the screenshots and signed-in browser checks are produced.

### Main components
- **`web/`**: the Next.js app. Server actions call the API with the reader's JWT.
- **`backend/routes/`**: the HTTP layer; validates input and hands over to use cases.
- **`backend/application/use_cases/`**: notes, review scheduling (`learning_outcomes.py`, `fsrs_scheduling.py`), imports, reminders, Ask AI (`ai_rag.py`), export and account deletion.
- **`backend/domain/`**: entities and ports (interfaces) the use cases depend on.
- **`backend/infrastructure/`**: adapters for Supabase, Gemini and in-memory test doubles.
- **`backend/scripts/`**: ordered SQL migrations `00`–`21`, applied deliberately.

---

## How it works, step by step

### A) Saving a takeaway
1. The reader writes a note on a book page. The API checks the book, the note type (`personal_note`, `key_takeaway` or `question`) and the length (max 5,000 characters).
2. The note is stored under the reader's own row-level-security policy.
3. **Takeaways and questions** get a first review scheduled **one day later**; personal notes do not become cards.
4. Gemini writes the recall question. If the model is unavailable or the budget is spent, the note keeps waiting for a real question.

### B) Reviewing a card
The reader answers in their head, reveals the answer and taps **Remembered** or **Struggled**:

| Current stage | Remembered → | Struggled → |
|---|---|---|
| 1 (1 day) | stage 2, in 3 days | stage 1, in 1 day |
| 2 (3 days) | stage 3, in 7 days | stage 1, in 1 day |
| 3 (7 days) | stage 4, in 14 days | stage 2, in 3 days |
| 4 (14 days) | stage 5, in 30 days | stage 3, in 7 days |
| 5 (30 days) | stays at 5, in 30 days | stage 3, in 7 days |

A struggle steps a card back, never all the way to zero from the top stages. The schedule is deterministic and unit-tested.

### C) Ask AI (retrieval-augmented generation)
1. The question is cleaned: delimiter-like tags and control characters are neutralised so a prompt cannot break out of its slot.
2. Explicit limits such as "under 300 pages" or "after 2000" become **hard filters**, not hints.
3. The question is embedded and the **five closest books** are fetched with pgvector.
4. If vector search is down, lexical or TF-IDF retrieval takes over; a popularity list is used only for unconstrained questions and is labelled as a fallback.
5. Gemini answers **only from the retrieved books**. If the answer cites a book outside that context, or the model fails, a **grounded fallback** lists the matching catalogue records instead.

---

## Decisions worth reading

- **Isolation in the database.** Reader tables use row-level security, checked by SQL tests that act as two different readers. Where a direct `DATABASE_URL` is configured, notes and interactions rely on query filters instead; the [database audit](docs/engineering/RENDER_DATABASE_SECURITY_AUDIT.md) covers that trade-off.
- **A reminder worker that can do almost nothing.** It gets only the readers due right now (address, count, first question), push devices and a send log; it cannot read notes, cards or the preferences table.
- **No generic filler cards.** When the AI budget is spent, notes wait for a real question instead of getting a permanent placeholder.
- **A "flaky" test that was a real bug.** On a threaded server, two simultaneous chats could corrupt a shared data frame and take recommendations down. The [story and the fix](docs/engineering/PHASE_4_REPORT.md).

---

## Setup and running

### Requirements
- Python 3.12
- Node.js 22
- A Supabase project (Auth + PostgreSQL with pgvector)
- Optional: a Gemini API key (without one, AI features use their fallbacks)

### Clone
```bash
git clone https://github.com/akifkeklik/libris.git
cd libris
```

### Configure
- Copy `backend/.env.example` to `.env` in the repo root and fill it in.
- Copy `web/.env.example` to `web/.env.local` and fill it in.
- Apply the migrations in `backend/scripts/` in order; see [docs/supabase_setup.md](docs/supabase_setup.md).

### Run
```bash
# Backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r backend/requirements-test.txt
python -m backend.app                               # http://localhost:5000

# Web
cd web && npm ci && npm run dev                     # http://localhost:3000
```

On Windows, `scripts/launch_dev.ps1` starts both. Full guide: [docs/setup.md](docs/setup.md).

### Test
```bash
ruff check backend/ && PYTHONPATH=. python -m pytest backend/tests/
cd web && npm run lint && npm test && npm run build && npm run test:e2e
```

CI runs all of this on every pull request, together with dependency audits, Docker builds and every migration applied to a throwaway PostgreSQL.

---

## Deployment and status

`main` deploys to Vercel (web) and Render (API). The API runs on a free tier that sleeps when idle, so the first visit after a quiet spell can take up to a minute.

What is built and what is live are kept apart (checked 2026-11-26):

| State | Features |
|---|---|
| **Live, checked** | Catalog, search, book pages, Ask AI answers from Gemini, six languages, PWA install files; saving a note (confirmed by the owner) |
| **Live, tested only outside production** | Review cards, imports, card editing, Anki and data export, account deletion. Their tables are in production |
| **Built, switched off** | Reminders (hidden until e-mail and scheduler are set up), FSRS (`FSRS_ENABLED`), Google sign-in (`NEXT_PUBLIC_AUTH_GOOGLE_ENABLED`) |
| **Not done** | Tests on real phones, legal review |

Remaining steps: [production checklist](docs/engineering/PRODUCTION_READINESS_CHECKLIST.md).

> **Note:** Migrations are applied deliberately, never automatically. Migration 14 drops retired tables, so back up first and read [docs/supabase_setup.md](docs/supabase_setup.md).

---

## Documentation

| Topic | Where |
|---|---|
| Architecture, design system | [ARCHITECTURE](docs/ARCHITECTURE.md) · [DESIGN_SYSTEM](docs/DESIGN_SYSTEM.md) |
| Phase reports | [1](docs/engineering/PHASE_1_REPORT.md) · [2](docs/engineering/PHASE_2_REPORT.md) · [3](docs/engineering/PHASE_3_REPORT.md) · [4](docs/engineering/PHASE_4_REPORT.md) · [5](docs/engineering/PHASE_5_REPORT.md) · [UI review](docs/engineering/UI_UX_REVIEW_REPORT.md) |
| AI evaluation and readiness | [Live evaluation](docs/engineering/AI_LIVE_EVALUATION_REPORT.md) · [Gemini readiness](docs/engineering/GEMINI_PRODUCTION_READINESS.md) |
| Going to production | [Checklist](docs/engineering/PRODUCTION_READINESS_CHECKLIST.md) · [Runbook](docs/engineering/PHASE_0_PRODUCTION_RUNBOOK.md) |
| Write-up | [How RAG systems really work](https://medium.com/@akifkeklik/rag-sistemleri-ger%C3%A7ekte-nas%C4%B1l-%C3%A7al%C4%B1%C5%9F%C4%B1r-5b7fb0436d14): embeddings, pgvector, clean architecture and AI evaluation, using Libris as the example (Medium, Turkish) |

Some engineering reports are written in Turkish.

---

## Security

Keep credentials in local env files, never in git. The Supabase service-role key stays on the server, and `ALLOWED_ORIGINS` must list trusted origins explicitly in production.

## License

[MIT](LICENSE) · Built by [Akif Keklik](https://github.com/akifkeklik)
