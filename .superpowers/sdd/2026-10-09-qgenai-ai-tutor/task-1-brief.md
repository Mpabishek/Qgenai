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

