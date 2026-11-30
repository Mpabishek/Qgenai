# Task 3 brief — Redesign Overview and Analytics

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Keep Overview actions and persisted analytics values real and preserve useful loading, empty, and error states.
- Style Analytics with the approved token system and a compact, accessible chart and session history.
- Page through all user-owned practice session and attempt rows in stable order so PostgREST's response cap cannot silently lower all-time values.
- Keep JEE/NEET/GATE MCQ and Easy/Medium/Hard filtering, unanswered exclusion, seven-day activity, and recent-session semantics unchanged.

## Files
`frontend/src/pages/Dashboard.jsx`, `frontend/src/pages/Analytics.jsx`, `frontend/src/App.css`, `frontend/src/lib/practiceAnalytics.js`, `frontend/tests/practiceAnalytics.test.js`.

## Verification
- Observe failure-first tests for page aggregation before implementing the helper.
- Test page ranges, final short page, error propagation, and aggregate rows across page boundaries.
- Run the full frontend test suite, lint, and production build.
- Rendered visual review remains blocked while local browser access to Vite is unavailable; do not represent static CSS checks as a visual pass.

## Constraints
- No schema, migration, provider, auth, question-bank, practice-scoring, or credential changes.
- Do not expose correct-answer data to dashboard analytics.
- Keep every Supabase read authenticated and user-filtered.
