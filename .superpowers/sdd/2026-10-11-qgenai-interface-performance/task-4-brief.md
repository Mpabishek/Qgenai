# Task 4 brief — Refine Practice setup, session, and results

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Improve Practice styling and responsive layout using the shared design tokens.
- Add explicit selected-state and progress semantics and accessible labels.
- Keep configuration, backend request payloads, answer submission, and answer-key isolation unchanged.
- Report skipped questions distinctly from answered-but-incorrect responses.

## Files
`frontend/src/pages/Practice.jsx`, `frontend/src/App.css`, `frontend/tests/responsiveShell.test.js`.

## Verification
- A failure-first responsive contract check exposed missing content wrapping/touch sizing before CSS changes.
- Focused test: `npm test -- --test-name-pattern "practice choices"` → pass; `npm run lint` → exit 0.
- Full suite/build validation follows in Task 7. Rendered visual review remains blocked by local browser access.
