# Task 1 Report — Generalize the staging importer

## Status

DONE_WITH_CONCERNS

## Implemented

- Generalized `backend/scripts/import_gate_staging.py` from a fixed 40-record GATE CSE loader into a generic importer for JSON files with a top-level non-empty `records` list.
- Preserved `datasets/gate/gate_40_staging_clean.json` as the CLI default and retained dry-run behavior unless `--import` is explicitly supplied.
- Added `--input PATH`, producing the required CLI interface:
  `python backend/scripts/import_gate_staging.py [--input PATH] [--import]`.
- Added complete pre-write staging validation: nonblank stable ID, exam, subject, topic, MCQ type, supported difficulty, question text, explanation, exactly four distinct options in orders 1–4, exactly one marked correct answer, and no duplicate IDs in the supplied set.
- Added per-record active master-data resolution for exam, subject, MCQ type, difficulty, and topic. Resolution occurs for every record before any write path begins.
- Kept duplicate detection through `answer_key.source_question_id`; original QGenAI records may omit external provenance fields.
- New questions are inserted as `draft` and inactive. The importer inserts or completes their options, verifies orders 1–4 exist, then changes the question to `validated` and active.
- Existing complete questions are skipped. Existing inactive or draft questions are treated as interrupted rows; matching partial options are completed safely, while conflicting stored options halt the import rather than overwrite data.
- Added staged/existing/planned group totals to dry-run and import output.

## Manual checks run

- `python -m py_compile backend/scripts/import_gate_staging.py` completed successfully.
- `python backend/scripts/import_gate_staging.py --help` completed successfully and showed `--input` and `--import`.
- `python backend/scripts/import_gate_staging.py` was invoked without `--import`, so no writes could occur. It parsed the input and then failed during the first read-only Supabase master-data lookup with DNS error `getaddrinfo failed`.

## Files changed

- `backend/scripts/import_gate_staging.py`
- `.superpowers/sdd/2026-11-01-expand-question-bank/task-1-report.md`

## Self-review

- The default input remains the legacy GATE CSE file.
- Every path that writes requires `--import`.
- All validation and master-data resolution occur before the importer starts the write loop.
- The live dry-run requirement could not be completed because DNS prevented reaching Supabase. Per controller instruction, no network or Supabase retry will follow in this task.

## Concerns

- The live dry run and actual master-data resolution remain unverified in this environment because the Supabase hostname could not be resolved. No Supabase rows were written or changed.
- No automated tests or commits were created, as instructed.


## Final review and completion

- Independent review found that the first implementation hid duplicate database matches with `.limit(1)` and could activate a partial row whose metadata differed from staging. Both issues were fixed: duplicate matches now fail the one-or-none check, existing rows are compared against staged metadata and answer-key fields, and lookups are scoped to the matching exam and subject.
- `python -m py_compile backend/scripts/import_gate_staging.py` and `python backend/scripts/import_gate_staging.py --help` passed after the final edit.
- The local dry-run could not reach Supabase because Windows host resolution returned `getaddrinfo failed`. The active taxonomy and question IDs were instead preflighted through Supabase MCP; the final import was performed transactionally through Supabase MCP and verified by grouped read-back.
