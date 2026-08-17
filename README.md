# QGenAI

QGenAI is an in-progress competitive-exam preparation platform. It will provide **AI-generated practice questions configured for a selected examination**, practice sessions, progress tracking, and personalised next-practice suggestions. Initial exam profiles will be JEE, NEET, GATE, and UPSC.

> Exam-specific syllabus and examination-pattern data will be verified from authoritative sources before it is added. QGenAI does not claim to generate official examination questions.

## Current foundation

The current application foundation is a real, small full-stack connection:

```text
React frontend -> FastAPI JSON API -> GET /api/v1/health
```

The page shows the live response from the backend. The dashboard text is explicitly a **DEVELOPMENT PLACEHOLDER**; it does not represent real learner data or implemented AI features.

## Database design

Phase 4 adds a reviewed, local Supabase PostgreSQL migration. It defines one relational model for all exams and includes constraints, indexes, and Row Level Security policies. It has **not** been applied to a Supabase project because no remote project or credentials have been configured.

Read the [database design](docs/architecture/database-design.md) and [database/RLS decision](docs/decisions/0001-supabase-postgresql-and-rls.md) before applying the migration.

The migration has no seed records. In particular, it contains no claimed official syllabus, questions, student records, performance statistics, API keys, or AI output.

## Technology stack

- Frontend: React, JavaScript, HTML, CSS, Vite
- Backend: Python and FastAPI
- Planned data platform: Supabase PostgreSQL, Auth, and Storage
- Planned AI: a provider-independent backend service adapter

## Project structure

```text
Qgenai/
├── frontend/                         # React user interface
│   ├── src/api/                      # Calls to the backend API
│   └── src/components/               # Reusable interface states/components
├── backend/                          # FastAPI application
│   └── app/api/v1/health.py          # Current health-check route
├── supabase/migrations/              # Reviewed local database migrations
├── docs/architecture/                # Architecture documentation
├── docs/decisions/                   # Recorded technical decisions
├── evaluation/                       # Future AI evaluation materials
└── README.md
```

## Start the backend

Open a terminal in the `backend` folder and run:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

`Activate.ps1` selects the project’s private Python environment. `uvicorn` starts FastAPI locally. The API should be available at `http://127.0.0.1:8000`, and `http://127.0.0.1:8000/api/v1/health` should return JSON.

If PowerShell prevents script activation, use this command instead:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Start the frontend

Open a second terminal in the `frontend` folder and run:

```powershell
npm run dev
```

Vite prints a local browser address, normally `http://localhost:5173`. Open that address while the backend is running. The Backend connection card should show the real API response.

## Environment variables

- `frontend/.env.example` contains `VITE_API_BASE_URL`. Variables beginning with `VITE_` are visible to the browser, so they must never contain secrets.
- `backend/.env.example` contains safe local settings and commented examples of future secret names.
- Copy either example to `.env` only when local values need changing. `.env` files are ignored by Git.
- Future Supabase service-role and AI-provider keys belong only in the backend environment, never in React source or `VITE_` variables.

## Current limitations

Not implemented yet: authentication, Supabase project connection, database deployment, exam configuration data, question generation, practice sessions, analytics, recommendations, PDF processing, RAG, embeddings, difficulty analysis, and deployment.

## Project status

- Current phase: Phase 4 - Database Design and Multi-Exam Data Model
- Current capability: full-stack health check plus an unapplied local database design
- Next planned phase: authentication and user management, after approval

## Future phases

1. Authentication and user management
2. Verified multi-exam configuration data
3. Basic question generation and practice
4. Analytics, RAG, evaluation, and advanced features in incremental stages
