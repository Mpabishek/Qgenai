# Task 6 brief — Align login, signup, and password reset

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Apply shared academic styling to sign-in, signup, email reset, and password reset.
- Keep Supabase actions, callback routes, validation, and recovery flow intact.
- Associate labels, add autocomplete/status/error semantics, allow narrow/short screens to scroll, and ensure rejected auth requests clear pending UI state.

## Files
`frontend/src/pages/Login.jsx`, `frontend/src/pages/Signup.jsx`, `frontend/src/pages/PasswordReset.jsx`, `frontend/src/App.css`, `frontend/tests/responsiveShell.test.js`.

## Verification
- A failure-first auth layout contract check exposed clipped vertical overflow and missing comfortable input sizing before styling.
- Focused auth navigation/CSS tests and lint pass; full suite/build validation follows in Task 7.
- Rendered visual review remains blocked by local browser access.
