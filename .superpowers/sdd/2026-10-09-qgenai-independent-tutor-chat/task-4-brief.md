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


