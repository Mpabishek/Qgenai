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

