### Task 2: Authenticated chat request and route

**Files:**
- Modify: `backend/app/api/v1/tutor.py`
- Test: `backend/tests/test_tutor_api.py`

**Interfaces:**
- Consumes: Task 1 `generate_tutor_chat_reply(...)`, existing auth helpers `get_access_token` / `verify_user`, `_provider_config()`, `get_provider_status()`, and `load_topic_tutor_context(...)`.
- Produces: TutorChatMessage(role: Literal["user", "assistant"], content: str), TutorChatRequest(topic: str | None, review_topic_id: UUID | None, messages: list[TutorChatMessage]), and authenticated POST /api/v1/tutor/chat. Response: { "topic": string, "reply": string }.

- [ ] **Step 1: Write failing request validation and route tests**

Add test_free_topic_chat_uses_no_practice_client, test_review_chat_uses_only_verified_context, test_foreign_or_empty_review_topic_returns_404_before_provider, test_chat_requires_auth_and_configured_provider, and test_chat_rejects_bad_message_sequence_and_size_before_provider. Assert review context comes from the verified user/topic loader, contains at most five mistakes, and contains no account identifier. Validate messages as 1–12 entries alternating from user and ending in user; trim entries, limit each to 2,000 characters, and limit aggregate content to 10,000 characters. Require a non-empty topic up to 160 characters only when review_topic_id is absent. On review requests derive the active label from backend context and ignore any browser topic label.

- [ ] **Step 2: Run the focused API tests and confirm they fail for the missing route/schema**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_api.py -v`
Expected: the new chat route/model tests fail because the route and request models are not implemented.

- [ ] **Step 3: Implement request validation and `POST /tutor/chat` in `backend/app/api/v1/tutor.py`**

Authenticate before any practice or provider work. Check provider setup and return the existing sanitized provider_setup_required response if incomplete. For free-topic requests, require a trimmed topic and do not call get_user_supabase, get_trusted_supabase, or any practice loader. For review requests, call load_topic_tutor_context with the verified user ID and submitted UUID; return 404 when there is no eligible context. Construct the provider label from that context as exam · subject · topic and omit account identifiers. Pass only validated messages and backend-built context to Task 1. Map provider failures to the existing sanitized 502 response shape. Do not log request bodies.

- [ ] **Step 4: Run the focused API tests**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_api.py -v`
Expected: auth, validation, ownership, provider-setup, and no-practice-query behaviors pass without real Supabase or provider requests.

---


