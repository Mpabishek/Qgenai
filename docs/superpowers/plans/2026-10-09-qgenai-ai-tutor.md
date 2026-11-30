# QGenAI AI Tutor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** Add an honest, provider-backed tutor that teaches from a signed-in student’s completed JEE, NEET, and GATE MCQ mistakes and shows user-scoped weakness statistics.

**Architecture:** FastAPI verifies the user and reads their attempts through the user-token Supabase client and RLS. A separate backend-only service client reads question context only for those verified attempts; a provider adapter supports OpenAI Responses and Gemini `generateContent`. The React dashboard displays the real insight summary, an AI Tutor view, setup/error states, and a route into preselected targeted practice.

**Tech Stack:** React 19, Vite, JavaScript, Node built-in test runner, FastAPI, Pydantic, Supabase Python client, httpx, Python `unittest`.

**Spec:** `docs/superpowers/specs/2026-10-09-qgenai-ai-tutor-design.md`

## Global Constraints

- Preserve Supabase Auth, Practice, Analytics, and the JEE/NEET/GATE MCQ-only scope.
- `practice_attempts` and `practice_sessions` remain the source of truth.
- Use the signed-in user token and explicit user filters for all attempt/session reads.
- Load correct answers and explanations only on the server and only for completed sessions.
- Do not apply migrations, write production data, or edit `.env` secret values.
- Keep provider keys and service-role credentials backend-only; send no account ID or email to the model.
- With no configured provider, show setup state and return no fabricated lesson.
- Preserve all pre-existing staged, unstaged, and untracked project work.

## Review Focus

1. Empty history must show zero review counts and no invented accuracy; test this in Task 2 and the Tutor empty state in Task 3.
2. Topics with fewer than three attempts must retain their sample count and show “early signal”; test in Tasks 2 and 3.
3. Same-named topics in different exams or subjects must remain separate; test in Task 2.
4. In-progress, unsupported-exam, and non-MCQ sessions must not enter insights or lesson context; test in Task 2.
5. Invalid provider JSON, provider timeouts, or a topic with no user-owned mistakes must fail clearly without returning a canned lesson or privileged question data; test in Tasks 1 and 2.

---

### Task 1: Provider configuration and server-only clients

**Files:**
- Create: `backend/app/core/trusted_supabase.py`
- Create: `backend/app/services/tutor_providers.py`
- Create: `backend/tests/test_tutor_providers.py`
- Modify: `backend/app/core/config.py`
- Modify: `backend/requirements.txt`

**Interfaces:**
- Produces `ProviderConfig(provider: str, api_key: str, model: str)` and `ProviderStatus(provider: str, configured: bool, missing_settings: list[str])`.
- Produces `TutorLesson(likely_gap: str, concept_explanation: str, solving_steps: list[str], question_feedback: list[str], check_for_understanding: str)`.
- Produces `get_provider_status(config: ProviderConfig) -> ProviderStatus` and `async generate_tutor_lesson(context: dict, config: ProviderConfig, transport: httpx.AsyncBaseTransport | None = None) -> TutorLesson`.
- `get_trusted_supabase() -> Client` lazily creates a server-only Supabase client from `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`; it is never used to read attempts.

- [ ] **Step 1: Write failing provider tests**

In `backend/tests/test_tutor_providers.py`, assert that `disabled` and missing key/model configurations return `configured=False`; an OpenAI mock request uses `/v1/responses` and bearer auth; a Gemini mock request uses `:generateContent` and `x-goog-api-key`; each valid JSON response becomes `TutorLesson`; malformed JSON, provider HTTP errors, and timeout raise a provider error without a fallback lesson.

- [ ] **Step 2: Run the focused tests and confirm they fail for missing interfaces**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: failures name the missing provider configuration or generation interfaces.

- [ ] **Step 3: Implement configuration, lazy trusted client, and both HTTP adapters**

Add backend settings `TUTOR_PROVIDER` (default `disabled`), `OPENAI_API_KEY`, `OPENAI_MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, and `SUPABASE_SERVICE_ROLE_KEY`. Use injected `httpx` mock transports in tests and a bounded request timeout. Declare the currently used direct runtime dependencies `supabase==2.31.0` and `httpx==0.28.1` in `backend/requirements.txt`.

- [ ] **Step 4: Re-run provider tests**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: all provider configuration and adapter tests pass without network calls.

---

### Task 2: User-scoped tutor insights and lesson API

**Files:**
- Create: `backend/app/services/tutor.py`
- Create: `backend/app/api/v1/tutor.py`
- Create: `backend/tests/test_tutor_data.py`
- Create: `backend/tests/test_tutor_api.py`
- Modify: `backend/app/api/v1/router.py`

**Interfaces:**
- `build_tutor_overview(sessions: list[dict], attempts: list[dict], provider_status: ProviderStatus) -> dict` returns aggregate counts and topic rows with IDs, exam/subject/topic labels, `attempts`, `answered`, `correct`, `incorrect`, `unanswered`, `accuracy`, `miss_rate`, `early_signal`, and a valid five-question practice preset.
- `load_user_tutor_overview(user_client: Client, trusted_client: Client, user_id: str, provider_status: ProviderStatus) -> dict` loads private rows only through `user_client` with `user_id` filters, then loads related labels through `trusted_client`.
- `load_topic_tutor_context(user_client: Client, trusted_client: Client, user_id: str, topic_id: str) -> dict` verifies eligible user-owned mistakes first, then loads question/option/key/explanation context for at most the latest five mistakes.
- `GET /api/v1/tutor/overview` returns the authenticated user’s provider status and insights.
- `POST /api/v1/tutor/lesson` accepts `{ "topic_id": "..." }`, verifies that topic has completed user-owned mistakes, and returns the validated lesson plus a five-question practice preset.

- [ ] **Step 1: Write failing aggregation and API tests**

In `test_tutor_data.py`, assert wrong and unanswered counts are separate, accuracy excludes unanswered attempts, miss rate includes them, empty history has `accuracy=None`, early signals include the sample count, same labels stay separated by exam/subject, and unsupported/in-progress sessions are excluded. In `test_tutor_api.py`, assert missing auth returns 401, a topic without the current user’s completed mistakes returns 404 before any privileged question query, only the latest five user-owned mistakes are loaded, and disabled-provider overview remains useful while lesson requests return a setup response.

- [ ] **Step 2: Run the focused tests and confirm expected failures**

Run from `backend`: `python -m unittest discover -s tests -p 'test_tutor_*.py' -v`
Expected: the new service/route imports or specified behaviors fail before implementation.

- [ ] **Step 3: Implement the data service and authenticated routes**

Read sessions/attempts through `get_user_supabase(access_token)` and explicit `user_id` filters. Restrict to completed supported MCQ sessions. Read related labels and question content through the trusted client only after collecting IDs from the user-scoped result. Rank topics by miss rate descending, then miss count; flag fewer than three attempts as early signal. Reuse the existing bearer-token verification flow and include the router.

- [ ] **Step 4: Re-run focused backend tests**

Run from `backend`: `python -m unittest discover -s tests -p 'test_tutor_*.py' -v`
Expected: all new tutor service/API tests pass; no real Supabase or model request occurs.

---

### Task 3: Dashboard tutor experience and targeted practice

**Files:**
- Create: `frontend/src/api/tutor.js`
- Create: `frontend/src/lib/tutorViewModel.js`
- Create: `frontend/src/pages/Tutor.jsx`
- Create: `frontend/tests/tutorViewModel.test.js`
- Modify: `frontend/src/App.jsx`
- Modify: `frontend/src/App.css`
- Modify: `frontend/src/pages/Dashboard.jsx`
- Modify: `frontend/src/pages/Practice.jsx`
- Modify: `frontend/package.json`

**Interfaces:**
- `fetchTutorOverview(accessToken, fetchImpl = fetch) -> Promise<TutorOverview>` and `requestTutorLesson(topicId, accessToken, fetchImpl = fetch) -> Promise<TutorLessonResponse>` send bearer tokens only to the QGenAI backend.
- `getTutorViewState({ loading, error, overview }) -> 'loading' | 'error' | 'setup' | 'empty' | 'ready'` selects explicit UI states.
- `createPracticePreset(topic) -> { exam, subject, topic, difficulty, questionType: 'MCQ', questionCount: 5 }` uses only backend-returned supported metadata.
- `resolvePracticePreset(preset, exams, subjects, topics, difficulties) -> selection | null` validates the preset against loaded Supabase master data before applying it.

- [ ] **Step 1: Write failing view-model tests**

In `frontend/tests/tutorViewModel.test.js`, assert loading, error, provider setup, empty history, and ready states; verify a real topic produces a five-question MCQ preset with its returned exam/subject/topic/difficulty and an unavailable preset resolves to `null`.

- [ ] **Step 2: Run the focused test and confirm it fails**

Run from `frontend`: `node --test tests/tutorViewModel.test.js`
Expected: failure because the tutor view-model module is not implemented.

- [ ] **Step 3: Implement view model, API helpers, Tutor page, and dashboard integration**

Add AI Tutor navigation and route rendering inside the existing dashboard. Show real incorrect/unanswered totals and topic sample sizes; keep existing Analytics intact. Show provider setup without lesson claims when unavailable. For a requested lesson, show a clear loading/error state and disclose that the selected question/answer context is sent to the configured provider. Route targeted practice through `App.jsx` and apply a validated preset after `Practice.jsx` loads master data; use five MCQs at the most recent missed difficulty.

- [ ] **Step 4: Re-run focused frontend tests**

Run from `frontend`: `node --test tests/tutorViewModel.test.js`
Expected: all state and preset tests pass.

- [ ] **Step 5: Add and run the repository frontend test script**

Add `"test": "node --test"` to `frontend/package.json`. Run from `frontend`: `npm test`.
Expected: existing auth/analytics tests and the new tutor tests pass.

---

### Task 4: Full verification

**Files:**
- No additional source files; verify the completed changes.

- [ ] **Step 1: Run all backend tests**

Run from `backend`: `python -m unittest discover -s tests -v`.
Expected: all existing Practice security tests and new tutor tests pass.

- [ ] **Step 2: Run frontend tests, lint, and production build**

Run from `frontend`: `npm test`, `npm run lint`, and `npm run build`.
Expected: each command exits successfully.

- [ ] **Step 3: Run backend syntax/import check and inspect final changes**

Run from `backend`: `python -m compileall -q app`. Then inspect `git status`, tracked diffs, and ignored-file timestamps to confirm no migration, `.env`, or unrelated user work changed.
Expected: backend modules compile, only planned tutor-related files are added/modified, and no database or secret files changed.

## Execution Notes

Implement natively in the existing QGenAI checkout because the task continues the user’s in-progress auth/practice/analytics work; creating a fresh worktree would omit its uncommitted changes. Do not stage or commit implementation changes: the checkout is on `main` with existing user work and Git author identity is unset.
