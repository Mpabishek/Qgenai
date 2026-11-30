# SDD ledger — plan: docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md

Baseline: 0804ae4 (main). Existing working tree is extensively dirty; preserve all existing work and do not stage or commit. User explicitly approved inline implementation in this checkout.

Ruling: keep implementation in the current checkout — user explicitly chose inline implementation; cost if wrong is mixing work with existing changes, mitigated by inspecting and editing only planned files and no stage/commit.
Ruling: replace unavailable Bash helper scripts with equivalent PowerShell-created SDD artifacts — Bash is unavailable in the Windows environment; cost if wrong is incomplete bookkeeping, mitigated by following the documented workspace structure and recording command evidence here.
Pre-flight shared interface: Task 1 creates lazy-loaded Dashboard and wraps Analytics/Tutor; Task 2 updates their shared shell markup/CSS — complete Task 1 first and preserve props/state contracts.
Pre-flight shared interface: Tasks 2-6 all modify App.css — perform sequentially and inspect accumulated CSS before each task.
Pre-flight shared interface: Task 3 page designs consume dashboard's analytics/tutor-overview data; exact metrics and existing helper semantics must remain unchanged.
Validation constraints: no DOM test dependency installed; use Node built-in tests for real helper and import-resolution behavior, production build for chunk boundaries, and visual checks for CSS. Python 3.14 currently blocks backend unittest startup inside asyncio self-pipe socket creation before test execution.

- [x] Task 1: Make page loading portable and split non-active screens.
- [x] Task 2: Establish design tokens and responsive app shell.
- [x] Task 3: Redesign Overview and Analytics.
- [x] Task 4: Refine Practice setup, session, and results.
- [x] Task 5: Refine AI Tutor chat and review queue.
- [x] Task 6: Align login, signup, and password reset.
- [ ] Task 7: Final quality and responsive review.

Task 1: complete (tests: `npm test` → 27/27 pass; `npm run lint` → exit 0; `npm run build` → exit 0; built chunk check → pass). The exact-case test failed first on `App.jsx: ./pages/SignUp`, then passed after correction. Baseline main JS was 464.20 kB / 129.14 kB gzip; after splitting main JS is 402.65 kB / 115.03 kB gzip, with separate Dashboard, Analytics, Tutor, Login, Signup, PasswordReset, and Practice chunks. No commit/stage.

Task 2: complete (current frontend tests → 31/31 pass; Task 1 lint/build evidence remains applicable; CSS token and computed cascade checks cover 360, 390, 720, 1024, and 1440 px). The user-visible app could not be opened in the local browser: browser navigation to the running Vite URL timed out and the shell could not access the localhost socket under the sandbox. The responsive contract tests are static CSS checks, not a rendered visual review; actual visual overlap and overflow checks remain for Task 7 if a browser becomes reachable. No commit/stage.

Task 3 preflight: `practiceAnalytics.js` already excludes unsupported exam/type/difficulty rows and blank unanswered rows; retain those rules. Dashboard currently fetches sessions/attempts in one PostgREST response without ranges, which can silently cap all-time analytics. Added failure-first tests for paged reads; expected RED observed before implementation because `fetchAllPages` did not exist.

Task 3: complete. Stable `id` keyset pagination reads all user-filtered sessions and attempts; lookup filters are batched (100 IDs, at most 4 concurrent batches). Tests cover exact page cursors, final short page, errors, batch splits, supported metric semantics, and mobile Analytics layout. Full frontend tests/lint/build pass.

Task 4: complete. Practice options now expose selected state to assistive technology, question progress has progressbar semantics, errors are alerts, inputs are explicitly labeled, and unanswered questions are separated from incorrect answered questions. Responsive CSS contract test failed before the styles, then passed. Full frontend suite passes.

Task 5: complete. Token-based Tutor cards/chat/markdown/composer styling added; transcript has bounded internal scrolling and review cards reflow. Existing general/review data boundaries, privacy copy, retry, pending lock, and safe Markdown code remain unchanged. Responsive contract test failed before the styles, then passed. Full frontend suite passes.

Task 6: complete. Auth pages align with tokens, labels/autocomplete and alert/status roles are explicit, narrow forms can scroll, and request failures clear loading state via `finally`. Responsive contract test failed before styling, then passed. Supabase auth actions and redirect paths remain intact.

Task 7: frontend final checks pass: `npm test` → 38/38, `npm run lint` → exit 0, `npm run build` → exit 0, `git diff --check` → clean. Built JS entry 402.65 kB / 115.03 kB gzip; CSS 53.52 kB / 10.02 kB gzip. Approx combined JS/CSS gzip is 12.1 kB lower than baseline (137.14 → 125.05 kB), excluding HTML and route chunks. Backend tests were not repeated because the same Python 3.14 Windows asyncio socket-pair startup blocker was observed earlier; no backend changes were made. Rendered responsive visual verification is still pending because local Vite could not be reached by the sandbox browser/socket.
