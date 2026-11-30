# Task 5 brief — Refine AI Tutor chat and review queue

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Style the Tutor statistics, review-topic cards, transcript, safe Markdown, and composer for desktop and phone.
- Keep general chat and practice-review chat separate and preserve privacy disclosure, pending protection, and honest provider errors.
- Keep the transcript bounded and scrollable, with the composer and mobile app navigation reachable.

## Files
`frontend/src/App.css`, `frontend/tests/responsiveShell.test.js`; existing Tutor logic and chat/Markdown helpers were preserved.

## Verification
- A failure-first responsive contract check exposed missing transcript scrolling and topic-card reflow before CSS changes.
- Focused chat/view-state tests and `npm run lint` pass. Full suite/build validation follows in Task 7.
- Rendered visual review remains blocked by local browser access.
