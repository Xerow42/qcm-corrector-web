# QCM Corrector
## Dashboard

![Dashboard](docs/screenshots/dashboard.png)

**English** · [Français](README.fr.md)

Web application of **QCM Corrector**, a platform that lets teachers create multiple-choice exams (QCM), publish correction sessions, and review the results produced by an AI-based grading pipeline (computer vision + machine learning + OCR on scanned answer sheets).

This repository contains **the Next.js frontend, a FastAPI backend and the standalone AI grading service**. The web app talks to FastAPI over HTTP/JSON; the AI service is called by the backend, not the browser.

**Current status:** The Next.js frontend builds successfully and includes a mock API for demonstrations. Backend authentication and ownership checks have automated tests, but the full PostgreSQL + OCR workflow has **not** been verified end-to-end. The legacy local scanner depends on components not included here; those endpoints return an unavailable-service response when those components are missing. Do not deploy the backend with real student data without further authorization, schema and integration verification.

> Built as part of a 4-student end-of-year project at Junia ISEN (2025–2026).

![QCM editor](docs/screenshots/qcm-editor.png)
![Session results](docs/screenshots/session-results.png)

## Where this repo fits

```mermaid
flowchart LR
    Web["Web app<br/>(this repo: src/)"] -- "HTTP / JSON" --> API["FastAPI backend"]
    iOS["iOS scanning app"] -- "HTTP / JSON" --> API
    API --> AI["AI grading service<br/>(this repo: ai-service/)"]
    API --> DB[("PostgreSQL")]
    API --> Mail["SMTP<br/>(result e-mails)"]
```

The backend is in [`backend/`](backend), the AI service is in [`ai-service/`](ai-service), and the iOS client remains outside this repository. A standalone public frontend deployment does not automatically deploy its APIs or PostgreSQL database.

## Team and contributions

QCM Corrector was developed by a team of four engineering students at Junia ISEN (2025–2026), with responsibilities distributed across different components.

| Part | Contributor | In this repo |
| --- | --- | --- |
| **Web application** (Next.js / React / TypeScript) | **Khalil Lamrabet** — Frontend development, QCM management, dashboards and user interfaces | Yes — [`src/`](src) |
| **Database design and implementation** (PostgreSQL) | **Khalil Lamrabet** — Main contributor to relational database design, data modeling, SQL implementation and integrity constraints | MCD, MLD and database documentation — [`docs/DATABASE.md`](docs/DATABASE.md). Full SQL schema not yet included |
| **AI grading service** (OpenCV, TensorFlow/Keras, EasyOCR) | Primarily developed by other team members. **Khalil Lamrabet** participated in training the classification models on the answer-sheet dataset | Yes — [`ai-service/`](ai-service). Model inference and sheet analysis tested locally |
| **FastAPI backend** (API, scoring, PDF and email services) | Primarily developed by other team members, with additional security improvements and PostgreSQL integration tests | Yes — [`backend/`](backend) |
| **iOS scanning application** (Swift) | Developed by other team members | Not included |

The AI grading service has been successfully tested on an anonymized 60-question answer sheet, and three PostgreSQL security integration tests have passed locally. The complete frontend-to-database grading workflow has not yet been verified end-to-end.

## Status of this repository

This is an **educational project snapshot**, including backend source and the AI grading service. The web app contains: the dashboard, the MCQ list, the MCQ editor
(draft, autosave, publication), the sessions and results pages, and a read-only classes and students view.

The frontend login now calls the backend authentication endpoint and sends its bearer token on client-side API requests. Advanced administration, grading, upload and PDF flows are not yet verified end-to-end; some views are simplified relative to the project report.

The AI service (see below) has not been run end to end in the environment used to prepare this repository (no network
access to install TensorFlow/EasyOCR there); its Python source was verified to compile and its two model files were
verified to be valid, but it should be tested locally before you rely on it.

## AI grading service

[`ai-service/`](ai-service) is a standalone FastAPI service that takes a photo of a scanned answer sheet and returns
the detected student name, student number and answers for up to 60 questions, using OpenCV for image processing,
two TensorFlow/Keras models for checkbox classification, and EasyOCR for the name field. It was built primarily by
other members of the team; I participated in training the classification models on the answer-sheet dataset.

It is **not called directly by the web app** — the FastAPI backend communicates with it. See [`ai-service/README.md`](ai-service/README.md) for how it works, how to run it, and
why it is not a fit for Vercel's serverless functions (it needs OS-level libraries and keeps two models loaded in
memory, which means it needs a small VM or a host like Render, Railway, Fly.io or a Hugging Face Space instead).

## Features

- **Dashboard** — number of sessions, graded copies and copies needing manual review, plus the latest sessions.
- **QCM editor** — up to 60 questions with 4 choices (A–D), per-question weighting, single or multiple correct answers, live completeness check, autosave in the browser (`localStorage`), *save draft* and *publish* synchronised with the backend.
- **QCM list** — filter by status (all / published / draft / archived); resume the local draft.
- **Sessions & results** — per-session summary (copies, average score, manual checks, e-mail status) and per-student detail: weighted score, correct questions, detected answers, and a *valid / to check* status.
- **Admin view** — classes and their students, including the student identifiers to write on the answer sheets.
## QCM CREATION

![CREATE QCM](docs/screenshots/qcm-editor.png)
## Tech stack

## QCM RESULTS

![RESULTS](docs/screenshots/session-results.png)

| Area | Technology |
| --- | --- |
| Framework | Next.js 16 (App Router), React 19 |
| Language | TypeScript (strict mode) |
| Styling | Bootstrap 5 + custom CSS |
| Data fetching | Fetch API (`no-store`), typed API client in `src/lib/api/` |
| Tooling | ESLint (`eslint-config-next`) |

## Getting started

### Prerequisites

- Node.js **20.9 or later**
- The QCM Corrector FastAPI backend running and reachable (default: `http://127.0.0.1:8000`)

### Run locally

```bash
git clone https://github.com/Xerow42/qcm-corrector-web.git
cd qcm-corrector-web

cp .env.example .env.local   # then edit the values if needed
npm install
npm run dev
```

Open <http://localhost:3000>.

See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) to deploy it (Node.js server, Vercel) and to configure CORS on the backend.

### Demo mode (no backend needed)

The repository includes a small demo API with **fictitious data**, so you can try the interface (or take screenshots) without the real backend:

```bash
npm run mock-api   # terminal 1: demo API on http://127.0.0.1:8000
npm run dev        # terminal 2: the web app on http://localhost:3000
```

The data lives in memory only: publishing an MCQ in the editor adds a session to the list, and everything resets when you stop the server. It is a demo tool, not a replacement for the real backend.

### Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start the development server |
| `npm run build` | Create a production build |
| `npm start` | Serve the production build |
| `npm run lint` | Lint the code with ESLint |
| `npm run typecheck` | Type-check the project with TypeScript |
| `npm run check:secrets` | Scan the project for sensitive data before publishing |
| `npm run mock-api` | Start the demo API with fictitious data (no backend needed) |

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Base URL of the backend API |
| `NEXT_PUBLIC_DEMO_TEACHER_EMAIL` | `teacher@example.com` | Teacher e-mail pre-filled in the "New MCQ" form (must exist in your backend) |
| `NEXT_PUBLIC_DEMO_TEACHER_ID` | `1` | Teacher id pre-filled in the "New MCQ" form |

## Backend API used

| Method | Endpoint | Used for |
| --- | --- | --- |
| `GET` | `/api/sessions` | Dashboard, MCQ list, sessions list |
| `GET` | `/api/sessions/{id}/results` | Session results |
| `GET` | `/api/admin/classes` | Classes and students |
| `POST` | `/api/qcms/draft` | Save an MCQ draft |
| `POST` | `/api/qcms/sync` | Publish an MCQ (creates the session) |

Request and response types live in [`src/types/`](src/types) and the client code in [`src/lib/api/`](src/lib/api).

## Architecture

The code follows a simple layered, feature-oriented layout. Dependencies only point downwards:

```text
app/ (routes)  →  features/ + components/  →  hooks/ + lib/  →  types/
```

- **`app/`** contains routing only: each page composes components and hooks and holds almost no logic.
- **`features/`** holds the domain code of one area (`qcm`, `sessions`): components, hooks, validation, storage, constants.
- **`components/`** holds reusable, feature-agnostic UI (layout, badges, metric cards, login cards).
- **`hooks/`** and **`lib/`** hold shared technical code: the API client, configuration, formatting, `useApi`.
- **`types/`** holds the shared TypeScript types describing the backend contract.

## Project structure

```text
.
├── src/
│   ├── app/                       # Routes (Next.js App Router)
│   │   ├── layout.tsx             # HTML shell + top bar
│   │   ├── page.tsx               # Dashboard
│   │   ├── globals.css
│   │   ├── login/                 # Backend-authenticated login screens
│   │   ├── qcms/                  # MCQ list, editor (new), subject page
│   │   ├── sessions/              # Sessions list and results
│   │   └── admin/classes/         # Classes and students
│   ├── features/
│   │   ├── qcm/                   # Editor: components, hooks, validation, storage, rows
│   │   └── sessions/              # Result formatting helpers
│   ├── components/                # Shared UI: layout/, ui/, auth/
│   ├── hooks/useApi.ts            # Data-loading hook
│   ├── lib/
│   │   ├── api/                   # HTTP client + endpoints (sessions, classes, qcms)
│   │   ├── config.ts              # Environment configuration
│   │   ├── auth.ts                # Browser session token utilities
│   │   └── format.ts              # Formatting helpers
│   ├── config/site.ts             # Branding and navigation
│   └── types/                     # Shared types (qcm, session, school)
├── docs/                          # DATABASE.md (MCD/MLD), DEPLOYMENT.md
├── database/                      # Database design notes (DDL is not included)
├── backend/                       # FastAPI service and security tests
├── public/                        # Static assets
├── scripts/                       # check-secrets.mjs, mock-api.mjs (demo API)
├── .env.example
├── package.json
└── ai-service/                    # AI grading service (Python/FastAPI) — see ai-service/README.md
    ├── api_qcm/                   # app.py, service.py, models, box coordinates
    ├── docs/                      # API contracts (web + iOS)
    ├── requirements.txt / requirements-training.txt
    └── run_api.py
```

## Security

- **No secrets in the repository.** Configuration comes from environment variables; only `.env.example` (placeholders) is tracked, and `.env*` files are git-ignored.
- **Scan before every push.** `npm run check:secrets` fails if it finds hard-coded passwords or tokens, private keys, credentials in URLs, real-looking e-mail addresses, private IPs, or files such as `.env`, keys, database dumps and archives. It never prints the secret itself. On GitHub, also enable *Secret scanning* and *Push protection* (Settings → Code security).
- **`NEXT_PUBLIC_*` variables are public.** They are embedded in the browser bundle. Never store a secret in them.
- **Server error details are not displayed.** The API client shows a short message (FastAPI's `detail` field or a status code) instead of the raw response body.
- **Hardened defaults.** The app sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and `Permissions-Policy` headers, removes `X-Powered-By`, and asks search engines not to index it.
- **Drafts stay in the browser.** The in-progress MCQ, including correct answers, is stored unencrypted in the teacher's `localStorage`. Use *Cancel* to clear it on shared computers.
- **Authentication is implemented in the backend and frontend login.** Client API requests attach the signed token; the backend derives teacher identity from the verified session. The browser stores the token in `sessionStorage`, which is not an ideal production session model.

If a secret is ever committed by mistake, revoke and rotate it immediately: deleting it in a later commit does not remove it from the Git history.

## Known limitations

- A fully provisioned PostgreSQL database, secure accounts and the AI grading service are required for real login and correction workflows. The public mock API is for fictional demonstration data only.
- The *Subject PDF* page is a placeholder; printing relies on the browser (`Ctrl+P`).
- The interface is in French, without accented characters.
- Frontend linting, TypeScript checks and production build pass; browser end-to-end tests are not yet included. Backend unit tests cover authentication and selected authorization paths.
- The AI service (`ai-service/`) has not been run end to end in the environment used to prepare this repository; see [`ai-service/README.md`](ai-service/README.md) for exactly what was and was not verified.
- The web app does not call the AI service directly: the backend sits between them. Legacy local-scan dependencies are not included; some grading endpoints remain incomplete.
