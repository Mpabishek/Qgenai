# SDD ledger — plan: docs/superpowers/plans/2026-10-09-qgenai-ai-tutor.md

Pre-flight: Task 1 ProviderStatus and TutorLesson feed Task 2 overview/lesson routes; signatures align with the spec. Task 2 topic rows and lesson response feed Task 3 states and targeted practice; the MCQ preset is now explicit in the plan.

Ruling: Use the current main checkout — the user explicitly approved continuing the existing local implementation, and the dirty auth/practice/analytics changes are required context that a fresh worktree would omit. Cost if wrong: feature edits coexist with existing uncommitted work; preserve all unrelated changes and do not stage or commit.
Task 1: complete (commits 0804ae4..0804ae4, tests: python -m unittest discover -s tests -p test_tutor_providers.py -v → OK)
Task 2: complete (commits 0804ae4..0804ae4, tests: python -m unittest discover -s tests -p test_tutor_*.py -v → OK)
Task 3: complete (commits 0804ae4..0804ae4, tests: npm test → ℹ duration_ms 308.4453)
Task 4: complete (commits 0804ae4..0804ae4, tests: python -m unittest discover -s tests -v → OK)

Final review: Direct read-only review of the working tree (the review helper had no commit range because this plan intentionally creates no commits). Strengths: user-scoped attempts and session checks; MCQ-only boundary; backend-only provider/service-role credentials; no fabricated lesson; dashboard real stats and validated five-MCQ preset. Important finding fixed: defer trusted-client construction until user-owned completed attempts require metadata; empty overview now returns zero counts without service-role credentials, and a configured-provider topic with no user-owned mistakes returns 404. Added two API regression tests. Minor deferred: provider lesson schema accepts unknown extra fields; they are not returned to the browser. Verification after fix: backend unittest discovery 24/24; Python compileall passed; frontend tests 9/9, lint and build passed. git diff --check reports only the pre-existing blank line at EOF in the user-modified Login.jsx.
