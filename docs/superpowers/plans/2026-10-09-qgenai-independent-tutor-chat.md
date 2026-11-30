# QGenAI Independent Topic Tutor and Chat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add authenticated free-topic and practice-aware conversational tutoring to QGenAI while preserving real practice insights, targeted MCQ practice, and existing product flows.

**Architecture:** Add a separate conversational operation to the existing OpenAI/Gemini backend adapter, then expose it through an authenticated FastAPI route. A React chat state reducer and API helper will power a browser-session-only chat workspace on the existing AI Tutor page; review-card chats obtain mistake context only through the current ownership-first service loader.

**Tech Stack:** React 19, Vite, Node built-in test runner, FastAPI, Pydantic, httpx, Supabase Python client, Python `unittest`.

**Spec:** `docs/superpowers/specs/2026-10-09-qgenai-independent-tutor-chat-design.md`

## Global Constraints

- Preserve Supabase Auth, Practice, Analytics, and the current JEE/NEET/GATE MCQ-only scope for practice-derived insights.
- Keep the existing `/api/v1/tutor/overview` and `/api/v1/tutor/lesson` behavior available.
- The backend verifies the current Supabase access token; attempt/session reads use the user-token client and explicit user filters. Trusted server credentials are used only for related question metadata/content after ownership is established.
- Correct answers and stored explanations for MCQs may only be loaded by the backend for the signed-in user’s completed supported MCQ attempts. They must never be exposed before practice submission/completion.
- Provider keys remain backend-only. No secrets in frontend config, source control, logs, or model prompts.
- Do not change or seed production database data, schema, or secret values. The feature should require no migration and should not persist tutor conversations.
- The current checkout contains unrelated in-progress work. Keep any eventual implementation narrow and do not stage or commit implementation changes.

## Review Focus

- Forged, unowned, unsupported, or mistake-free `review_topic_id` must not reach trusted question-content reads or the provider; pin this in Task 2.
- Invalid roles/order, whitespace-only messages, and aggregate-size overflow must fail before provider invocation; pin this in Task 2.
- A free-topic chat must not instantiate the practice data clients or include practice history; pin this in Tasks 1 and 2.
- Provider timeout, 503, empty response, and malformed response must produce safe errors without transcript/key logging or a fabricated answer; pin this in Task 1.
- Topic switching and retry must reset or reuse the correct messages rather than duplicate them; pin this in Tasks 3 and 4. Confirm during Task 5 source review that chat state is not written to browser or server storage.

---

### Task 1: Conversational provider adapter

**Files:**
- Modify: `backend/app/services/tutor_providers.py`
- Test: `backend/tests/test_tutor_providers.py`

**Interfaces:**
- Consumes: existing `ProviderConfig`, `TutorProviderError`, `_post_with_transient_retry`, and provider response extraction conventions.
- Produces: `async generate_tutor_chat_reply(topic: str, messages: list[dict[str, str]], context: dict[str, Any] | None, config: ProviderConfig, transport: httpx.AsyncBaseTransport | None = None) -> str`. `context=None` means free-topic chat and must add no practice data. Review context is server-created by Task 2.

- [ ] **Step 1: Write failing adapter tests**

Add `test_openai_chat_sends_instructions_and_ordered_messages`, `test_gemini_chat_sends_system_instruction_and_ordered_messages`, `test_chat_adapter_omits_context_for_free_topic`, `test_chat_adapter_rejects_empty_or_malformed_provider_output`, and `test_chat_adapter_returns_safe_errors_without_logging_prompt_or_key`. Use `httpx.MockTransport`; assert the OpenAI request uses `/v1/responses`, Gemini uses `:generateContent`, and the original message role/order reaches each provider.

- [ ] **Step 2: Run the focused tests and confirm they fail for the missing interface**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: the new tests fail because the conversational adapter is not implemented.

- [ ] **Step 3: Implement `generate_tutor_chat_reply(...)` in `backend/app/services/tutor_providers.py`**

Use the existing timeout, 503, and retry helper. Send a fixed tutor system instruction separately from student messages; include review context only when non-None, label it as untrusted study context, and instruct the model to teach any academic topic accurately and step by step. Preserve user/assistant roles for OpenAI Responses input and map assistant to model in Gemini contents. Parse non-empty plain text from each provider current response format. Generalize provider failure wording so errors do not refer only to lesson; retain safe logs that include exception class only. Never log request messages, context, keys, or raw provider payloads; raise TutorProviderError instead of returning fallback text.

- [ ] **Step 4: Run the provider tests**

Run from `backend`: `python -m unittest discover -s tests -p test_tutor_providers.py -v`
Expected: all existing lesson adapter tests and new chat adapter tests pass without network calls.

---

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

### Task 3: Frontend chat API and state model

**Files:**
- Modify: `frontend/src/api/tutor.js`
- Create: `frontend/src/lib/tutorChatState.js`
- Test: `frontend/tests/tutorChatState.test.js`

**Interfaces:**
- Consumes: Task 2 request and response shapes.
- Produces: sendTutorChat({ topic, reviewTopicId, messages }, accessToken, fetchImpl = fetch) -> Promise<{ topic: string, reply: string }> and createTutorChatState() / tutorChatReducer(state, action). State fields are topic, reviewTopicId, messages, pending, and error.

- [ ] **Step 1: Write failing state and API helper tests**

Add tests test_starting_a_new_topic_clears_the_previous_thread, test_user_message_and_reply_append_in_order, test_retry_reuses_the_failed_user_message_without_duplicating_it, test_failure_preserves_the_composer_message_and_exposes_error, test_chat_api_sends_bearer_token_and_chat_payload, and test_chat_api_surfaces_sanitized_backend_errors. Reducer actions have exact payloads: start({ topic, reviewTopicId, messages }), send({ content }), reply({ content }), fail({ message }), retry(), and new-topic(). Keep at most the latest 12 transcript messages; before a request, drop oldest complete user/assistant pairs until the submitted list has at most 11 entries and at most 10,000 content characters. Verify reset returns an empty, non-pending state.

- [ ] **Step 2: Run the focused frontend test and confirm it fails**

Run from `frontend`: `node --test tests/tutorChatState.test.js`
Expected: failure because the state reducer and chat API helper are not implemented.

- [ ] **Step 3: Implement `sendTutorChat` and the pure chat reducer**

In tutor.js, POST only to the QGenAI backend /tutor/chat with the current bearer token and JSON fields topic, review_topic_id, and messages. In tutorChatState.js, implement the specified actions and fields. send appends one user entry; reply appends one assistant entry; fail preserves transcript and records a safe error; retry only sets pending and reuses the final user entry. new-topic returns a fresh empty state.

- [ ] **Step 4: Run the focused frontend tests**

Run from `frontend`: `node --test tests/tutorChatState.test.js`
Expected: reducer and API tests pass using mocked fetch; no API key exists in frontend code or requests.

---

### Task 4: Tutor page chat workspace

**Files:**
- Modify: `frontend/src/pages/Tutor.jsx`
- Modify: frontend/src/lib/tutorChatState.js
- Modify: `frontend/src/App.css`
- Test: `frontend/tests/tutorChatState.test.js`

**Interfaces:**
- Consumes: Task 3 `sendTutorChat`, `createTutorChatState`, and `tutorChatReducer`; existing `overview`, provider status, `onStartPractice`, and `createPracticePreset` props/helpers.
- Produces: an “Ask the Tutor” form and transcript on the existing AI Tutor page, with free-topic start, follow-up send/retry, new-topic reset, and review-card entry point. Also produces createReviewChatStart(topic) -> { topic, reviewTopicId, messages }, using an exam · subject · topic display label from the card and that card topic UUID.

- [ ] **Step 1: Add any missing state-level tests before changing the page**

Add test_review_chat_start_carries_topic_uuid_and_display_label and test_review_chat_payload_uses_review_id_and_seed_message. Assert createReviewChatStart returns the selected topic UUID, display label, and a single seed user message with the exact text “Teach this topic from my practice mistakes. Explain the concept and solving method step by step, then ask me one check question.” The UI presents this as a tutor-generated request/activity, not a student-entered message. Implement the helper only after these tests fail.

- [ ] **Step 2: Run the chat state tests and confirm the missing behavior fails**

Run from `frontend`: `node --test tests/tutorChatState.test.js`
Expected: the review-start helper tests fail because createReviewChatStart is not implemented yet.

- [ ] **Step 3: Implement the chat workspace in `Tutor.jsx` and `App.css`**

Keep the dashboard statistics, review queue, targeted MCQ practice, empty-history message, and setup state. Add a topic field (160 characters) and question composer (2,000 characters); free-topic messages use topic and no reviewTopicId. Implement createReviewChatStart(topic) using the verified topic card metadata and the fixed seed message; it does not send correctness data from the browser. Replace the review card lesson action with this chat start. Obtain the current Supabase access token for each request. Append assistant replies only on success; on failure preserve the final user message and offer retry without duplicating it. Disable send while pending or provider setup is incomplete. New topic clears topic, transcript, pending/error state; the next student submission begins the new conversation. Render the active topic and distinct privacy notices: free-topic requests include no practice history; review-topic requests include at most five recent eligible completed mistake records. Render replies as text with preserved line breaks; do not store transcript or API credentials in browser storage. Keep the existing /tutor/lesson API contract available even though the page review action now starts chat.

- [ ] **Step 4: Run state tests, frontend lint, and build**

Run from `frontend`: `node --test tests/tutorChatState.test.js`, `npm run lint`, and `npm run build`.
Expected: all chat state tests pass, lint has no errors, and Vite builds successfully.

---

### Task 5: Full regression and security verification

**Files:**
- No additional source files; verify the completed changes.

**Interfaces:**
- Consumes: Tasks 1–4 and the existing Practice, Analytics, Supabase Auth, and AI Tutor test suites.
- Produces: verified test/lint/build/backend-check results and a final review of the touched files.

- [ ] **Step 1: Run the full backend suite**

Run from `backend`: `python -m unittest discover -s tests -v`.
Expected: all existing and new backend tests pass without live Supabase writes or provider calls.

- [ ] **Step 2: Run the full frontend suite, lint, and production build**

Run from `frontend`: `npm test`, `npm run lint`, and `npm run build`.
Expected: all existing and new frontend tests pass, lint exits successfully, and the production build completes.

- [ ] **Step 3: Run Python syntax/import compilation**

Run from `backend`: `python -m compileall -q app`.
Expected: exit code 0.

- [ ] **Step 4: Inspect the final working tree and security-sensitive changes**

Inspect `git status --short`, relevant diffs, and the new files. Confirm no migration, `.env` value, provider key, production data, persistent chat storage, or unrelated pre-existing file was modified by this feature. Do not stage or commit implementation changes in this checkout.

---
