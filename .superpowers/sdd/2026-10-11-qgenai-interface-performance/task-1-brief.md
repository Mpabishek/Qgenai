# Task 1 brief — Make page loading portable and split non-active screens

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Correct the `Signup.jsx` import path casing.
- Lazy-load route pages behind one consistent accessible fallback without changing Supabase session recovery, auth events, reset routing, or practice preset state.
- Lazy-load Analytics and Tutor at the active-view boundary, retaining props/chat state and avoiding duplicate data calls.
- Add pure Node tests where production boundaries permit; no DOM dependency.

## Files
`frontend/src/App.jsx`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/App.css`, relevant `frontend/tests/*`.

## Verification
1. Case-sensitive relative import integration test must fail first on `./pages/SignUp` resolving to `Signup.jsx`.
2. Fix only after observing expected RED.
3. Run `npm test`, `npm run lint`, `npm run build` from `frontend`.
4. Confirm production output contains separate route/view chunks.
5. Read all command output and append exact outcomes to the ledger. Do not stage/commit.
