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


