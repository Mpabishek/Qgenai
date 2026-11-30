# QGenAI

QGenAI is a competitive-exam MCQ practice app for **JEE, NEET, and GATE**. It supports Easy, Medium, and Hard questions, Supabase authentication, saved practice sessions, and account-scoped performance analytics.

> Exam-specific syllabus and examination-pattern data will be verified from authoritative sources before it is added. QGenAI does not claim to generate official examination questions.

## Current capabilities

- Users sign in and create accounts with Supabase Auth.
- Practice loads existing MCQs from the configured Supabase question bank through the authenticated FastAPI API. Submissions are graded and saved as practice attempts.
- Analytics reads the signed-in user's practice sessions and attempts under Supabase Row Level Security and shows session counts, answer accuracy, recent results, difficulty breakdown, and seven-day activity.
- AI Tutor explains academic topics, supports follow-up chat, and can teach from the signed-in user's completed MCQ mistakes through a configured backend provider.
- **Question generation does not use an AI model.** Questions come from the configured question bank; no AI question-generation service is connected.

The health endpoint remains available at `/api/v1/health`.

## Database design

The repository includes a reviewed Supabase PostgreSQL migration with the relational model, constraints, indexes, and Row Level Security policies. This repository does not apply migrations automatically; check the target Supabase project before deploying schema changes.

Read the [database design](docs/architecture/database-design.md) and [database/RLS decision](docs/decisions/0001-supabase-postgresql-and-rls.md) before applying the migration.

The migration contains no seed records. In particular, it contains no claimed official syllabus, questions, student records, performance statistics, API keys, or AI output. Applying it to a remote database is a separate deployment action.

## Technology stack

- Frontend: React, JavaScript, HTML, CSS, Vite
- Backend: Python and FastAPI
- Data and authentication: Supabase PostgreSQL and Supabase Auth
- AI Tutor providers: Groq (Qwen), OpenAI, Gemini, or Mistral, configured on the backend

## Project structure

```text
Qgenai/
├── frontend/                         # React user interface
│   ├── src/api/                      # Calls to the backend API
│   └── src/components/               # Reusable interface states/components
├── backend/                          # FastAPI application
│   └── app/api/v1/                   # Health and practice routes
├── supabase/migrations/              # Reviewed local database migrations
├── docs/architecture/                # Architecture documentation
├── docs/decisions/                   # Recorded technical decisions
└── README.md
```

## Start the backend

Open a terminal in the `backend` folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

`Activate.ps1` selects the project’s private Python environment. The API should be available at `http://127.0.0.1:8000`, and `http://127.0.0.1:8000/api/v1/health` should return JSON.

If PowerShell prevents script activation, use this command instead:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Start the frontend

Open a second terminal in the `frontend` folder and run:

```powershell
npm run dev
```

Vite prints a local browser address, normally `http://localhost:5173`. Open that address while the backend is running.

## Environment variables

- The frontend reads `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and optionally `VITE_API_BASE_URL` from `frontend/.env`. The API URL defaults to `http://127.0.0.1:8000`.
- The backend reads `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from `backend/.env`; it also supports `APP_NAME`, `APP_VERSION`, `ENVIRONMENT`, and `BACKEND_CORS_ORIGINS`.
- For the free Groq option, set `TUTOR_PROVIDER=groq`, `GROQ_API_KEY`, and `GROQ_MODEL=qwen/qwen3.8-27b` in `backend/.env`. Groq currently labels this Qwen model as Preview, and free-tier rate limits apply. See [Groq rate limits](https://console.groq.com/docs/rate-limits).
- OpenAI, Gemini, and Mistral remain available by setting `TUTOR_PROVIDER` and their corresponding `*_API_KEY` and `*_MODEL` variables in `backend/.env`. Keep provider keys in the backend environment, never in `frontend/.env` or React code.
- `.env` files are ignored by Git. `VITE_` variables are visible in the browser bundle and must contain only public configuration. Never put a service-role key in frontend configuration.

## Current limitations

Not implemented: AI question generation, PDF processing, RAG, embeddings, and deployment automation. The app depends on an already configured Supabase project and question bank for sign-in and practice.

## Project status

- Current scope: JEE, NEET, and GATE MCQ practice at Easy, Medium, and Hard difficulty
- Current capability: Supabase authentication, question-bank practice, saved attempts, and user-scoped analytics
- AI question generation: not implemented
