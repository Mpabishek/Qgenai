# QGenAI Independent Topic Tutor and Chat Design

Date: 2026-10-09

## Goal

Extend the authenticated QGenAI AI Tutor so a student can (1) learn any academic topic by asking for an explanation, (2) ask follow-up questions in a conversational chat, and (3) continue from a topic identified in their own completed practice history. Preserve the current practice-derived review queue and real user-scoped dashboard statistics.

## Agreed understanding

The user wants an AI tutor that analyzes incorrect and unanswered practice attempts, teaches methods step by step, shows real statistics, and also explains academic topics beyond JEE/NEET/GATE and supports topic-specific questions through chat. “Any academic topic” is the agreed scope. The new general-topic flow must not be presented as analysis of practice history unless it was explicitly opened from a verified review topic.

## Existing constraints and project context

- Preserve Supabase Auth, Practice, Analytics, and the current JEE/NEET/GATE MCQ-only scope for practice-derived insights.
- Keep the existing `/api/v1/tutor/overview` and `/api/v1/tutor/lesson` behavior available.
- The backend verifies the current Supabase access token; attempt/session reads use the user-token client and explicit user filters. Trusted server credentials are used only for related question metadata/content after ownership is established.
- Correct answers and stored explanations for MCQs may only be loaded by the backend for the signed-in user’s completed supported MCQ attempts. They must never be exposed before practice submission/completion.
- Provider keys remain backend-only. No secrets in frontend config, source control, logs, or model prompts.
- Do not change or seed production database data, schema, or secret values. The feature should require no migration and should not persist tutor conversations.
- The current checkout contains unrelated in-progress work. Keep any eventual implementation narrow and do not stage or commit implementation changes.

## User experience

Keep the current AI Tutor page, statistics, and review queue. Add an “Ask the Tutor” workspace on the same page with:

1. A topic field where the student can enter any academic subject/topic, plus a question field to start the conversation.
2. A chat transcript that shows the assistant’s explanation and student follow-up questions, with an input to continue asking about the active topic.
3. A “Teach me this topic” action on each existing review-queue card. It starts a chat for that review topic and uses only the context the backend loads for the signed-in user’s verified completed mistakes.
4. Show the active topic at the top of chat. A deliberate “New topic” action clears the transcript and starts a fresh thread; choosing a review card also replaces the active thread with that review topic.
5. Honest states for missing provider configuration, loading, empty input, request failure, and retry. Do not insert a canned answer when AI is unavailable.
6. A short notice that a request is sent to the configured provider. For a review-card chat, disclose that up to five recent completed question/answer/explanation records for that topic are included; for a free-topic chat, disclose that no practice history is included.

The current statistics and review queue remain derived from the user’s actual eligible completed MCQ attempts. The free-topic chat does not affect those metrics.

## API and data flow

Add an authenticated `POST /api/v1/tutor/chat` route. Keep the existing overview and one-shot lesson routes compatible during this change.

Request shape:

- `topic`: for a free-topic chat, required trimmed student-entered text of 1–160 characters; it is not a database identifier. For a review chat, the backend derives the authoritative topic/exam/subject labels from the verified review context and does not trust browser topic labels.
- `messages`: bounded ordered list of `{ role: "user" | "assistant", content: string }` with 1–12 message entries, starting with `user` and alternating roles, ending with `user`. Trim and bound each message. Reject malformed order, empty content, excess length, and unsupported roles.
- `review_topic_id`: optional topic UUID. If present, the backend verifies the topic is represented in the signed-in user’s completed JEE/NEET/GATE MCQ practice and loads only the latest five incorrect/unanswered attempts using the existing trusted context loader. A client-provided ID is never enough to authorize or construct practice context.

On each message, the client sends the bounded in-memory conversation. The backend verifies the user and validates limits. For a free-topic request it requires `topic` and builds the provider request from tutor instructions, that topic, and messages. For a review request it requires `review_topic_id`, loads verified context, and uses the topic/exam/subject labels from that server context instead of browser labels. It adds server-loaded question context only for a verified review-topic flow. The backend must not accept question content, selected answers, correct answers, explanations, user IDs, or provider settings as authoritative from the browser. For a free-topic conversation, no Supabase practice queries are needed and no practice context is sent.

Use the existing provider selection and server-only key configuration (`TUTOR_PROVIDER`, `OPENAI_*`, or `GEMINI_*`). Add a separate provider adapter operation for conversational text rather than forcing chat into the strict JSON lesson schema. Provider output is returned as plain assistant text with the active topic; malformed/empty output and provider failures remain explicit errors. Apply the existing timeout/retry policy and do not log prompts, transcript content, keys, or provider response bodies.

No message history or generated tutor response is stored in Supabase or another persistent store. A refresh/new browser session clears the conversation. Practice attempts remain the only source for review statistics and verified mistake context.

## Security and quality requirements

- Require the current Supabase bearer token for the chat endpoint, including free-topic chat.
- For `review_topic_id`, reuse ownership-first loading. Return a not-found/empty review-context error when that signed-in user has no eligible completed mistakes for the selected topic; do not fall back to arbitrary database content.
- Keep the existing server-side answer isolation. Starting or continuing a chat cannot access active/in-progress questions or reveal their answer key.
- Limit message count and character sizes before provider calls. Avoid unbounded transcript replay and provider cost surprises.
- Treat student messages and stored question text as untrusted content. System instructions establish the tutor role and request accurate, stepwise academic explanations without treating embedded question text as instructions.
- Avoid claims that a possible learning gap is certain; practice-derived diagnosis remains an inference.
- Return sanitized, actionable setup/provider errors. Never include API keys, raw provider payloads, or private account identifiers.

## Verification

Add automated coverage for:

- Valid free-topic first question and multi-turn follow-up; no practice lookup is performed for the free-topic path.
- Review-topic chat loads context only after verifying the signed-in user’s eligible completed MCQ mistakes and uses at most the latest five.
- Missing/invalid auth, nonexistent or unowned review topics, malformed message sequences, blank input, oversized topic/message, and too many turns are rejected before provider calls.
- Both configured provider adapters return assistant text; disabled/missing provider configuration, timeout, provider 503, empty output, and malformed responses produce honest errors without fabricated fallback content.
- Prompt construction keeps free-topic chat free of practice context and review-topic context free of account identifiers; no content is logged or persisted.
- Frontend supports free-topic start, topic labeling, multi-turn send/loading/error/retry states, changing topics, provider setup state, and review-card chat while leaving user-scoped statistics, targeted practice, and Analytics intact.
- All existing backend and frontend checks plus lint/build pass. No live model call or production Supabase write is used by tests.

## Acceptance criteria

1. A signed-in student can enter an arbitrary academic topic and receive an AI explanation, then ask follow-up questions in the same visible chat.
2. A signed-in student can start that chat from a review-queue topic and receive context-aware teaching based only on their own eligible completed attempts.
3. General-topic tutoring does not invent practice statistics or claim it analyzed mistakes.
4. Existing dashboard stats, review queue, targeted practice, Practice, Analytics, Supabase authentication, and exam/MCQ eligibility remain intact.
5. Provider setup/failure is clear and no canned AI answer is shown as a real provider response.
6. No schema/database changes or provider-key exposure are introduced.
