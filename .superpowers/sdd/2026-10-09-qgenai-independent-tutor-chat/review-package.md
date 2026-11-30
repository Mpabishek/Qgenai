# Final review package — QGenAI independent Tutor/chat

## Review request
Review the newly implemented chat feature only. Do not edit files. Report actionable defects by severity with file and line references, or say no findings. Do not treat pre-existing uncommitted changes as part of this feature.

## Approved scope
- Any academic-topic chat and follow-up questions.
- Practice-review chat based only on the signed-in user's completed eligible JEE/NEET/GATE MCQ mistakes, at most five recent records.
- Existing user-scoped Tutor statistics, targeted MCQ practice, Supabase Auth, Practice, and Analytics remain available.
- Provider keys remain backend-only. No DB/schema/secrets changes or persistent chat history.
- Wrong answers and stored explanations are used only after completed submission; no answer-key leakage before submission.

## Files changed or created for this feature
- backend/app/services/tutor_providers.py
- backend/app/api/v1/tutor.py
- backend/tests/test_tutor_providers.py
- backend/tests/test_tutor_api.py
- frontend/src/api/tutor.js
- frontend/src/lib/tutorChatState.js
- frontend/src/pages/Tutor.jsx
- frontend/src/App.css (review only the added tutor-chat rules; this file had pre-existing unrelated modifications)
- frontend/tests/tutorChatState.test.js

## Review focus
- Auth and ownership-first context for review chat; free-topic path performs no practice reads.
- Request validation, bounded transcript behavior, retry and topic-reset behavior.
- Student-controlled data does not become trusted context; no account IDs or keys reach provider/logs.
- Provider handling is honest on timeout, 503, empty and malformed replies.
- The UI discloses provider data flow and keeps chat in memory only.
- Potential React state races or conversation sequencing failures.

## Verification already run
- Backend: 44 unittest tests pass; Python compileall passes.
- Frontend: 21 Node tests pass; oxlint passes; Vite production build passes.
- No live AI provider or Supabase calls were used.
- Repository contains pre-existing unrelated in-progress changes; no files staged or committed.
