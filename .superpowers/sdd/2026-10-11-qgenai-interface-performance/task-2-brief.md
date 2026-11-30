# Task 2 brief — Establish design tokens and the responsive application shell

Plan: `docs/superpowers/plans/2026-10-11-qgenai-interface-performance.md`
BASE: `0804ae4`

## Scope
- Define shared color, typography, spacing, radius, shadow, focus, and motion tokens.
- Rework the authenticated shell with a stable desktop rail, clear header, centered content, and explicit stacking/scroll ownership.
- Provide tablet collapse and a labeled, touch-friendly, safe-area-aware mobile bottom navigation.
- Use consistent inline SVG navigation icons with accessible text labels; add visible focus and reduced-motion rules.

## Files
`frontend/src/index.css`, `frontend/src/App.css`, `frontend/src/pages/Dashboard.jsx`, optionally `frontend/src/components/AppIcon.jsx`.

## Verification
- Review all existing shell/responsive rules before writing.
- Verify frontend unit tests, lint, build.
- Inspect responsive layouts at 360, 390, 720, 1024, and 1440 px; confirm no horizontal page overflow or header/nav/content overlap. Check keyboard focus and reduced-motion.
- No external UI dependency; no unrelated behavior changes. Keep shell edits sequential with later page styling tasks.
