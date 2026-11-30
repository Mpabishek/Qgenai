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

