# QGenAI AI Tutor Design

Date: 2026-10-09

## Goal

Turn the existing QGenAI practice history into a useful, honest tutor for signed-in JEE, NEET, and GATE students. It should identify actual incorrect and unanswered MCQ attempts, explain the relevant concept and solving method step by step, recommend targeted practice, and show real user-scoped weakness statistics on the dashboard.

## Existing project constraints

- Preserve Supabase Auth, Practice, Analytics, and the JEE/NEET/GATE MCQ-only scope.
- `practice_attempts` and `practice_sessions` are the source of truth. The existing client uses the signed-in user token and RLS for private attempt data.
- Correct answers and question explanations remain server-only until a session is completed.
- The working tree already contains user changes; keep implementation edits narrow and preserve all unrelated staged, unstaged, and untracked files.
- Do not apply migrations, write production data, or edit `.env` secret values.

## Proposed design

### Data and security flow

1. The authenticated dashboard requests tutor readiness and topic-level insights from FastAPI using the current Supabase access token.
2. FastAPI verifies the user. It reads that user’s attempts and sessions through a Supabase client carrying the user token, so RLS and an explicit user filter both apply.
3. The service includes only completed sessions whose exam is JEE, NEET, or GATE and whose question type is MCQ. It groups topics by exam, subject, and topic so same-named topics in different exams stay separate. An empty saved answer is unanswered; `is_correct = false` with a recorded answer is incorrect. Accuracy uses answered attempts only; the tutor’s review count includes incorrect and unanswered attempts.
4. Topic miss rate is `(incorrect + unanswered) / recorded attempts`; accuracy is `correct / answered`. Rank topics with at least one miss by miss rate descending, then miss count descending, and always show the sample count. Label topics with fewer than three recorded attempts as an early signal. Insights use all eligible completed attempts.
5. For a lesson, the client submits a topic identifier. The backend first verifies that the signed-in user has eligible mistakes for that topic, then uses a separate backend-only trusted Supabase client to retrieve question text, options, correct answers, and stored explanations for at most the five most recent incorrect or unanswered attempts in that topic. It never trusts correctness or answer data supplied by the browser.
6. The backend sends only the minimum question and answer context needed for the requested lesson to the selected AI provider. It omits account identifiers and email addresses, does not persist prompts or model output, and returns a structured lesson only after validating the provider response.

### Provider adapter and setup state

Use a small provider interface with two real implementations:

- OpenAI Responses API, configured with `OPENAI_API_KEY` and `OPENAI_MODEL`.
- Gemini `generateContent` API, configured with `GEMINI_API_KEY` and `GEMINI_MODEL`.

Select the provider using a backend-only `TUTOR_PROVIDER` setting (`openai`, `gemini`, or `disabled`). If the selected provider or its key/model is missing, the status endpoint reports `setup_required`, the UI explains which backend settings are missing, and lesson requests return a clear setup response. No canned or fabricated AI lesson is returned. Provider errors are reported as retryable failures without logging secrets or full student content.

OpenAI API reference: https://developers.openai.com/api/reference/overview
Gemini API guide: https://ai.google.dev/gemini-api/docs/generate-content
Gemini key security: https://ai.google.dev/gemini-api/docs/generate-content/api-key

### Tutor response

A lesson contains:

- The topic and exam context.
- A clearly labeled likely knowledge gap, distinguishing evidence from inference.
- A plain-language concept explanation.
- Ordered solving steps tied to the student’s real missed or skipped items.
- Why the submitted answer was incorrect, or what to do first when the item was skipped.
- One short check-for-understanding prompt that does not reveal its answer.
- A targeted practice recommendation using the existing exam, subject, topic, difficulty, and MCQ selection flow.

### Dashboard and interface

- Add an authenticated AI Tutor view to the existing dashboard navigation.
- Show the number of incorrect and unanswered questions, weakest topics, accuracy, and sample counts from the signed-in user’s completed MCQ attempts. Do not imply a topic is weak without showing its attempt count.
- Let a student request a lesson for a topic and start targeted practice using the existing Practice flow.
- If there is no history, show a real empty state that directs the student to MCQ Practice. If no provider is configured, keep user-derived insights visible and show an honest setup state in the tutor area.
- Indicate that the selected question/answer context is sent to the configured provider when the student requests a lesson.

### Storage and deployment boundaries

No database migration or schema/data write is needed. Insights are calculated from existing RLS-filtered records. No API key is added to frontend configuration or source control. The code reads optional provider settings only from backend environment configuration; the existing backend `.env` file is not edited.

## Verification

- Backend tests cover authentication and ownership isolation, completed-session/MCQ scoping, incorrect and unanswered aggregation, no lesson generation when configuration is absent, provider request/response validation for both providers, and safe error handling.
- Frontend tests cover real topic statistics, unanswered classification, empty and setup states, and targeted practice navigation.
- Run the existing and new backend tests, frontend tests, lint, and production build.
- No live model request or Supabase write is used by tests. Since no provider key/model is currently configured, verify setup behavior and adapter contracts; report that live generation requires provider credentials.
