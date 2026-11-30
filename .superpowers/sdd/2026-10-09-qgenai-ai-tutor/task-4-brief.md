### Task 4: Full verification

**Files:**
- No additional source files; verify the completed changes.

- [ ] **Step 1: Run all backend tests**

Run from `backend`: `python -m unittest discover -s tests -v`.
Expected: all existing Practice security tests and new tutor tests pass.

- [ ] **Step 2: Run frontend tests, lint, and production build**

Run from `frontend`: `npm test`, `npm run lint`, and `npm run build`.
Expected: each command exits successfully.

- [ ] **Step 3: Run backend syntax/import check and inspect final changes**

Run from `backend`: `python -m compileall -q app`. Then inspect `git status`, tracked diffs, and ignored-file timestamps to confirm no migration, `.env`, or unrelated user work changed.
Expected: backend modules compile, only planned tutor-related files are added/modified, and no database or secret files changed.

## Execution Notes

Implement natively in the existing QGenAI checkout because the task continues the user’s in-progress auth/practice/analytics work; creating a fresh worktree would omit its uncommitted changes. Do not stage or commit implementation changes: the checkout is on `main` with existing user work and Git author identity is unset.
