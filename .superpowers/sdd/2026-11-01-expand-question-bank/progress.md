# SDD ledger — plan: docs/superpowers/plans/2026-11-01-expand-question-bank.md

## Setup
- User approved implementation plan and chose the team approach with independent review.
- User explicitly chose the current workspace to preserve existing uncommitted project files.
- Current checkout is on `main` and has extensive pre-existing modifications and untracked files; do not stage or alter unrelated files.
- Creating a branch failed because `.git` is read-only. Bash helper scripts also could not start in this host. Continue without Git metadata changes; create task-specific file snapshots and review packages under this plan workspace.
- No automated tests are planned or authorized. Use only the content, dry-run, and read-back checks specified in the approved plan.

## Preflight scan

| Plan task(s) | Shared file or interface | Producer / consumer | Finding and ruling |
|---|---|---|---|
| 1 with 2, 3, 4 | importer CLI and JSON `records` schema | Task 1 produces `--input` support; Tasks 2–4 provide records | Compatible: data tasks follow Task 1 interface and use `source_question_id`, exam, subject, difficulty, topic, text, options, answer key, and explanation. |
| 2 with 3 | `datasets/question_bank/supplemental_questions.json` | Task 2 adds GATE; Task 3 extends JEE | Separate task files avoid write conflicts; Task 5 combines them. Counts and prefixes are disjoint. |
| 3 with 4 | `datasets/question_bank/supplemental_questions.json` | Task 3 adds JEE; Task 4 extends NEET | Separate task files avoid write conflicts; Task 5 combines them. Counts and prefixes are disjoint. |
| 2–4 with 5 | supplemental JSON | Tasks 2–4 produce; Task 5 reviews | Task 5 runs only after all three data tasks; required totals sum to 613. |
| 1, 2–5 with 6 | importer, supplemental JSON, active master rows | Tasks 1–5 prepare; Task 6 imports and reads back | Compatible: staged data is fully validated and active masters checked before import; MCP SQL was used because the local Supabase host lookup failed. |
| Task 1 | `backend/scripts/import_gate_staging.py` | Existing script default; generic `--input` and `--import` additions | Preserve legacy GATE CSE input and no-write default. For interrupted rows, leave them inactive until all four options exist; reruns finish incomplete rows. |
| Task 2 | GATE record schema | Task adds 186 GATE records | Self-consistent: target additions are 13/0/23 for GATE CSE and 25/25/25 for the other two subjects. |
| Task 3 | JEE record schema | Task adds 222 JEE records | Self-consistent: target additions are 25/25/25 for Chemistry and Mathematics, 24/24/24 for Physics. |
| Task 4 | NEET record schema | Task adds 205 NEET records | Self-consistent: Biology 18/12/25 and Chemistry/Physics 25/25/25. |
| Task 5 | all records and existing live counts | Content review and dry-run before Task 6 | Self-consistent: 613 staged additions plus 63 existing questions yield 676; all 27 final groups are 25–30. |
| Task 6 | external Supabase state | Task consumes staged records and importer | User already authorized import in the approved design; perform only after Task 5 succeeds, then query grouped counts. |

## Decisions / rulings
- Ruling: Keep current working directory because the user chose it to preserve extensive uncommitted project files — a fresh managed worktree does not copy those files — cost if wrong: changes remain in the shared checkout, so all edits are limited to explicit task files.
- Ruling: Do not add or run automated tests because the user did not request testing; retain the approved dry-run, content checks, and grouped database read-back as task completion checks — cost if wrong: no automated regression suite will be produced.
- Ruling: No commit or branch creation is possible while `.git` is read-only; use file-level snapshots and explicit task-specific review packages instead — cost if wrong: Git history will not contain task commits in this environment.

## Task progress
- Task 1: complete — generalized importer, resolved independent review findings, syntax/help checks passed. Local Supabase dry-run could not resolve the host; MCP preflight and import used instead.
- Task 2: complete — 186 GATE additions; all planned counts and schema confirmed; peer-reviewed.
- Task 3: complete — 222 JEE additions; duplicate stems and identified answer errors repaired; peer-reviewed.
- Task 4: complete — 205 NEET additions; active topic mismatch repaired; hard-tier items revised; peer-reviewed.
- Task 5: complete — combined 613-record file; 27 planned group counts, 613 unique IDs/stems, and all option/key/explanation checks passed.
- Task 6: complete — 613 rows imported through transactional Supabase MCP batches; grouped read-back matches all targets, 676 total active validated MCQs, and 0 invalid option sets.


## Completion evidence

- Live pre-import topic lookup confirmed every staged topic exists and is active. A source-ID lookup confirmed no `QGENAI_` rows already existed.
- Supabase MCP import was executed in one transaction per exam-subject. Each transaction resolved active exam, subject, topic, MCQ, and difficulty masters; inserted draft/inactive questions and options; checked four options and one correct option; then activated and validated the questions.
- Grouped live read-back confirmed 25 questions in every target group except GATE Computer Science Medium at 26 (existing questions preserved). All 27 groups are within the requested 25–30 range.
- Independent review checked each dataset; no automated tests were added or run.
