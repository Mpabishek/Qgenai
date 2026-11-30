# QGenAI Responsive Interface and Performance Design

Date: 2026-10-11

## Goal

Make the existing QGenAI student app feel cohesive, polished, responsive, and dependable on desktop and mobile. Improve navigation, readability, page hierarchy, interaction feedback, and initial loading without changing what the product does or how its student data is protected.

The approved visual direction is a light academic workspace with deep navy text and restrained teal/indigo accents.

## Existing product and constraints

- Frontend: React 19 and Vite 8. Backend: FastAPI. Authentication and student practice data use Supabase.
- Preserve Supabase authentication, password reset, JEE/NEET/GATE MCQ practice at Easy/Medium/Hard, saved attempts, dashboard statistics, and Analytics definitions.
- Preserve both AI Tutor modes: general academic topic chat and review chat based on the signed-in student’s eligible completed attempts. Keep the configured provider and its credentials on the backend.
- Correct answers and stored question explanations remain behind the backend and unavailable before submission/completion. Keep existing user-scoped Supabase access and ownership checks.
- Do not change or seed production data, database schema, migrations, credentials, or provider configuration as part of this interface work.
- Preserve unrelated uncommitted work in the existing checkout. Do not stage or commit changes.
- No new UI framework or icon dependency is required for this redesign.

## Audit findings

- `frontend/src/App.css` is a roughly 3,800-line shared stylesheet with multiple overlapping responsive sections. Page structure and styling have grown together.
- The authenticated shell uses a fixed desktop sidebar and sticky top bar; on narrow screens the sidebar becomes a wrapping header navigation. The screenshots show the top bar sitting over page content during long-page captures, so the new shell must have a predictable stacking and scrolling model.
- `Dashboard.jsx` imports Analytics and Tutor eagerly. Its dashboard data effect requests all session and attempt rows without an explicit page bound, then loads metadata for the returned sessions. Any optimization must not silently truncate all-time statistics or change their definitions.
- `App.jsx` imports `./pages/SignUp`, while the checked-in filename is `Signup.jsx`. This case mismatch can break on case-sensitive build hosts.
- Existing frontend baseline: 26 tests passed; lint and production build passed. The current production JS bundle is about 464 kB minified (129 kB gzip), with CSS about 38 kB (8 kB gzip).
- The backend unit-test run stalls before its first async test body. A faulthandler trace points to Python 3.14 on Windows blocking while `asyncio` creates its socket pair in `IsolatedAsyncioTestCase` setup. Changing event-loop policy did not resolve it. This is an environment/runtime test-runner blocker, not evidence of a provider request hang.
- AI Tutor currently has loading, setup, error, retry, empty, review, and general-chat states. These should be styled consistently and remain honest; never replace a real provider failure with a canned answer.

## Proposed experience

### Visual system

- Use a soft cool-neutral page background, white content surfaces, dark navy text, and a limited teal/indigo action palette. Use semantic colors for success, warning, and failure.
- Establish shared spacing, radius, border, shadow, typography, and focus-ring tokens. Keep type and contrast clear at normal browser zoom and avoid low-contrast tiny captions.
- Use consistent inline/vector icons for navigation and action affordances instead of decorative Unicode glyphs. Icons must have accessible labels when they convey meaning.
- Keep motion subtle and honor `prefers-reduced-motion`.

### App shell and responsive layout

- Desktop: a stable left navigation rail, a clear top bar, and a centered content column with a readable maximum width. Keep the main content min-width safe so tables and cards cannot force viewport overflow.
- Tablet: collapse or narrow the rail before content becomes cramped; preserve labeled navigation and comfortable targets.
- Mobile: replace the wrapping sidebar with a compact header and a labeled bottom navigation for Overview, Practice, AI Tutor, and Analytics. Respect safe-area insets and keep the current page’s primary action reachable above the navigation.
- Define one deliberate scroll container and stacking order so the header and navigation do not cover headings, form controls, chat messages, or error banners.
- Use responsive grids: four summary metrics on wide layouts, two on tablet, one or two on mobile as space allows; stack analytical panels on narrow screens. Session tables must scroll within their panel or transform to a readable compact presentation.

### Page treatment

- Overview: prioritize the next useful action, recent progress, and a small set of meaningful summaries. Keep empty states useful and avoid turning all data into equal-weight cards.
- Practice setup and active session: retain the current exam/subject/topic/difficulty/count flow and question interaction. Improve grouping, selected states, progress visibility, and touch/keyboard handling. The correct answer and explanation remain hidden until the existing submit/review point.
- Analytics: retain current metric definitions and chart meaning. Improve chart labels, responsive layout, table readability, and loading/empty/error states.
- AI Tutor: retain the independent academic-topic and practice-review flows. Clearly distinguish a general chat from a verified review chat; make the active topic, transcript, composer, pending status, retry error, and new-topic action easy to follow. Render tutor Markdown safely and legibly.
- Login, signup, and password reset: align them with the same type, color, spacing, focus, and error patterns while preserving existing Supabase actions.

### Reliability, accessibility, and performance

- Correct the case-sensitive signup import so builds resolve consistently across Windows and Linux.
- Load Analytics and Tutor only when opened if the current component boundaries allow it without changing navigation state or data behavior.
- Review duplicate/unneeded requests and cancellation during view changes. For the analytics history read, do not silently cap records: use stable pagination or another verified approach if needed, and preserve exact all-time totals and seven-day activity semantics.
- Provide clear, user-safe loading, empty, setup, success, and recoverable error feedback. Keep retry actions tied to the failed operation and prevent accidental duplicate submissions.
- Support keyboard navigation, visible focus, semantic headings/landmarks, form labels, status announcements, reduced motion, and touch targets appropriate for phone screens.
- Keep provider secrets, user identifiers, correct answers, and unverified practice content out of browser-visible state and logs.

## Scope exclusions

- No database redesign, migration, production data edits, or schema assumptions.
- No changes to AI provider selection, model, quota, billing, or provider API contract unless a separate issue is discovered and approved.
- No AI question generation, PDF/RAG features, or new exam/content scope.
- No promise of zero defects or zero latency under all networks/devices; the deliverable should state what checks were run and any remaining environment or provider limitations.

## Acceptance criteria

1. Overview, Practice setup/session/results, Analytics, AI Tutor, login, signup, and password reset use a coherent light academic design with consistent spacing, colors, typography, controls, and error states.
2. Desktop, tablet, and phone layouts remain readable and usable at representative widths from 360 px through 1440 px, without accidental horizontal page overflow or navigation covering content.
3. Keyboard users can reach and operate every navigation item, form control, quiz choice, chat action, and retry action with a visible focus state; screen readers receive labels and status/error updates.
4. Existing Supabase auth, practice submission/scoring, answer isolation, analytics calculations, targeted practice, general-topic tutoring, and verified review tutoring retain their behavior.
5. All-time analytics are not silently truncated by a performance optimization. Any pagination preserves exact totals and ordering.
6. The production frontend build resolves imports case-sensitively and loads non-active dashboard views only when appropriate.
7. Existing frontend tests, lint, and production build pass. Backend checks are run in a runtime where `IsolatedAsyncioTestCase` can initialize; otherwise the socket-pair startup blocker and verification gap are reported explicitly.
8. No secrets are added to source control, no production DB/schema/data is changed, and no AI content is fabricated during an error.

## Review decision

The user approved the light academic visual direction for equal desktop/mobile priority. The user must review and approve this written scope before an implementation plan is prepared.
