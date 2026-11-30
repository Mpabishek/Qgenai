# QGenAI Responsive Interface and Performance Implementation Plan

> **For agentic workers:** implement one task at a time, preserve the existing working tree, and run the listed checks before moving to the next task. Do not stage or commit changes.

**Goal:** Deliver the approved light academic redesign with equal desktop/mobile care, improving coherence, readability, navigation, feedback, and initial loading while preserving all existing product behavior and data protection.

**Architecture:** Keep the React/FastAPI/Supabase architecture. Add shared visual tokens and a reliable responsive app shell, then update the existing page components without changing their business behavior. Use React lazy loading only at current page/view boundaries. Keep analytics definitions exact and never conceal a provider or backend failure.

**Tech stack:** React 19, Vite 8, plain CSS, Supabase JS, FastAPI, Python `unittest`, Node built-in test runner.

**Spec:** `docs/superpowers/specs/2026-10-11-qgenai-interface-performance-design.md`

## Global constraints

- Preserve Supabase Auth, JEE/NEET/GATE MCQ practice, Easy/Medium/Hard difficulty, question submission/scoring, analytics meanings, and both Tutor modes.
- Keep answer keys/explanations on the backend until the existing submission/review point. Keep provider credentials backend-only and review practice content user-scoped.
- No database schema/migration/production-data edits, provider change, question-bank change, or new UI dependency.
- This checkout already has unrelated modified, deleted, and untracked files. Inspect `git status --short` before editing, preserve all of them, and only add the new work described by this plan.
- Don’t claim zero defects or zero latency. Report exact commands, results, and environment limitations.
- Do not run real provider calls or production Supabase writes during validation.

## Review focus

- Mobile navigation and sticky elements must not cover content or the Tutor composer.
- Keep controls keyboard-operable, labeled, and visibly focused; honor reduced-motion preferences.
- If practice history is paginated, aggregate every page in stable order and preserve exact all-time metrics. Never silently cap statistics to one API response.
- Lazy loading must not drop or duplicate view state, chat state, or user-triggered practice presets.
- Retain safe Markdown rendering; do not render provider output as raw HTML.
- A quota/provider failure remains an actionable error with retry, never a fake tutor response.

---

### Task 1: Make page loading portable and split non-active screens

**Files:**
- Modify: `frontend/src/App.jsx`
- Modify: `frontend/src/pages/Dashboard.jsx`
- Modify: `frontend/src/App.css`
- Test/verify: `frontend/tests/*`, Vite production build

- [x] Correct the `Signup.jsx` import path casing.
- [x] Lazy-load route pages behind a consistent accessible fallback. Keep Supabase session recovery, auth events, reset-password routing, and the selected practice preset unchanged.
- [x] Lazy-load Analytics and Tutor at the existing active-view boundary. Keep their props and chat state stable while switching views, and avoid introducing duplicate calls.
- [x] Add/update pure Node tests only where current helper boundaries make behavior testable without introducing a DOM-test dependency.
- [x] Run `npm test`, `npm run lint`, and `npm run build`; confirm the build emits separate route/view chunks and resolves the case-sensitive import.

### Task 2: Establish design tokens and the responsive application shell

**Files:**
- Modify: `frontend/src/index.css`
- Modify: `frontend/src/App.css`
- Modify: `frontend/src/pages/Dashboard.jsx`
- Create if useful: `frontend/src/components/AppIcon.jsx`

- [x] Define CSS variables for canvas/surfaces, text, borders, action and status colors, spacing, radii, shadows, typography, focus rings, and motion.
- [x] Rework the authenticated shell with a stable desktop sidebar, clear header, centered content width, and explicit stacking/scroll ownership.
- [x] Add a labeled, touch-friendly mobile bottom navigation with safe-area padding; collapse the sidebar appropriately at tablet widths.
- [x] Replace navigation/action Unicode glyphs with a small consistent inline icon set and accessible labels.
- [x] Add visible focus, high-contrast interaction states, and reduced-motion handling.
- [x] Check responsive CSS contracts at 360, 390, 720, 1024, and 1440 px. **Rendered visual review remains pending:** the sandbox browser could not reach the local Vite server, so CSS tests do not prove zero overflow or overlap.

### Task 3: Redesign Overview and Analytics

**Files:**
- Modify: `frontend/src/pages/Dashboard.jsx`
- Modify: `frontend/src/pages/Analytics.jsx`
- Modify: `frontend/src/App.css`
- Modify/add: `frontend/src/lib/practiceAnalytics.js`, `frontend/tests/practiceAnalytics.test.js` only if a verified data-loading change requires it

- [x] Rebalance Overview hierarchy around welcome, start-practice action, progress summary, and next action; keep real values and useful no-history/error states.
- [x] Align Analytics cards, activity chart, difficulty breakdown, and recent sessions with the new token system; keep labels and current metric definitions.
- [x] Make chart/table content readable on phone sizes, using a local scroll region or compact layout instead of page overflow.
- [x] Audit session and attempt query bounds. Stable ID-cursor pages read all rows; bounded metadata batches avoid oversized filters; analytics definitions remain unchanged.
- [x] Add or update tests for aggregates spanning page boundaries and retain current unanswered-answer counting behavior.
- [x] Run focused analytics tests, then the full frontend test/lint/build checks.

### Task 4: Refine Practice setup, session, and results

**Files:**
- Modify: `frontend/src/pages/Practice.jsx`
- Modify: `frontend/src/App.css`
- Add/update only relevant pure-helper tests under `frontend/tests/`

- [x] Improve the setup flow’s visual grouping, selected exam/difficulty/count states, validation feedback, loading state, and small-screen spacing.
- [x] Improve active-session progress, question/options readability, answer selection focus, and submit confirmation/results layout.
- [x] Preserve exam/subject/topic/difficulty/count behavior, session submission, grading, retry/error messaging, and the invariant that correct answers are not available before submission.
- [x] Add keyboard pressed state, labels, progress semantics, long-text wrapping, and responsive CSS contract coverage; focused tests and lint pass.

### Task 5: Refine AI Tutor chat and review queue

**Files:**
- Modify: `frontend/src/pages/Tutor.jsx`
- Modify: `frontend/src/App.css`
- Modify only if needed: `frontend/src/lib/tutorChatState.js`, `frontend/src/lib/tutorMarkdown.js`, `frontend/tests/tutorChatState.test.js`, `frontend/tests/tutorMarkdown.test.js`

- [x] Improve the statistics, review-topic cards, active-topic label, transcript, Markdown hierarchy/code/formula readability, composer, and responsive chat height.
- [x] Keep general-topic chat distinct from practice-review chat, including the current privacy disclosure.
- [x] Make pending, provider-setup, provider-quota/error, retry, and new-topic states clear and accessible; existing pending guards prevent duplicate sends.
- [x] Add responsive CSS contract coverage for transcript scrolling and topic-card reflow; focused Tutor tests and lint pass. Rendered visual review remains pending.

### Task 6: Align login, signup, and password reset

**Files:**
- Modify: `frontend/src/pages/Login.jsx`
- Modify: `frontend/src/pages/Signup.jsx`
- Modify: `frontend/src/pages/PasswordReset.jsx`
- Modify: `frontend/src/App.css`

- [x] Apply the shared typography, surfaces, spacing, field, button, focus, error, and success states.
- [x] Preserve all Supabase actions, password validation, reset redirects, and auth callback behavior; add exception-safe request cleanup and associated labels/status announcements.
- [x] Add responsive CSS contract coverage for scrollable narrow forms and focused controls; full frontend tests, lint, and build pass.

### Task 7: Final quality and responsive review

**Files:**
- Review only changed files plus relevant current tests/build configuration.

- [x] Review the scoped diff and confirm this work did not touch `.env`, credentials, production data, or the unrelated pre-existing dirty files.
- [x] Run `npm test` (38/38), `npm run lint`, and `npm run build` from `frontend`; `git diff --check` is clean.
- [x] Backend tests remain unrun because prior attempts on this same Python 3.14 Windows runtime blocked in asyncio socketpair initialization before test execution; do not claim backend verification.
- [ ] Perform the rendered visual pass at 360, 390, 720, 1024, and 1440 px across the listed screens. The current sandbox browser cannot reach local Vite; static CSS contracts are not a substitute for this visual check.
- [x] Bundle comparison: initial JS gzip 129.14 → 115.03 kB and CSS gzip 8.00 → 10.02 kB; combined transfer estimate falls ~12.1 kB. No runtime latency claim.
- [x] Report exact changed files, validation results, and remaining environment/provider limits.

## Execution notes

- Execute sequentially in the current checkout to retain the student’s existing uncommitted feature work; do not create or switch to a clean checkout that omits it.
- User approved inline implementation in the current checkout; no stage or commit.

