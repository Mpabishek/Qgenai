# Expand Question Bank Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Add 613 original MCQs and bring each of QGenAI's 27 configured exam-subject-difficulty groups to 25–30 active validated questions.

**Architecture:** Keep reviewable per-exam supplemental JSON files plus a combined import file; generalize the existing staging importer to resolve exam, subject, difficulty, and topic from each record. The importer stays dry-run by default. If local host resolution blocks its Supabase connection, use Supabase MCP with a transactionally equivalent import and read back grouped counts.

**Tech Stack:** JSON staging data, Python, existing Supabase Python client, Supabase/PostgreSQL.

**Spec:** `docs/superpowers/specs/2026-11-01-question-bank-coverage-design.md`

## Global Constraints

- Use the nine currently active exam-subject combinations and their active topics; stop and report if they changed.
- Add 613 original, non-copied MCQs; each has four distinct ordered options, exactly one correct option, a useful explanation, and a stable unique ID.
- Final counts are 25 per group, except GATE Computer Science Medium remains at 26; all groups must be in the 25–30 range.
- Preserve existing question rows and the current schema, app behavior, and RLS policies.
- Keep dry-run as the default; `--import` is required for writes.
- Keep service-role credentials in the existing backend environment file only.
- If local DNS prevents the staging importer from reaching Supabase, use Supabase MCP for the same active-master preflight, transactional draft/options/activation flow, and grouped read-back; do not retry a failing network path.

## Review Focus

- Malformed staging records: stop before the first database write and identify the record.
- Unknown or inactive exam, subject, difficulty, or topic: stop before the first database write and identify the missing master row.
- Duplicate IDs or records already imported: skip completed records safely and report the counts; never create duplicates.
- Partial question/option writes: leave incomplete questions inactive and make reruns able to finish them safely.
- Counts drift between staging and live data: read back all 27 groups and report any group outside 25–30 rather than claiming completion.

---

### Task 1: Generalize the staging importer

**Files:**
- Modify: `backend/scripts/import_gate_staging.py`
- Preserve as the default input: `datasets/gate/gate_40_staging_clean.json`

**Interfaces:**
- CLI: `python backend/scripts/import_gate_staging.py [--input PATH] [--import]`
- `--input` selects any staging JSON with a top-level `records` list; when omitted, retain the existing GATE CSE path.
- `--import` enables writes; omitting it validates and reports only.

- [x] Replace the exact-40-record loader with generic record-list loading while preserving the legacy GATE CSE default.
- [x] Resolve each record's active exam, subject, MCQ type, difficulty, and topic from Supabase; reject unknown, inactive, or mismatched master data before writes.
- [x] Validate nonblank stable IDs, question text, explanation, four distinct options, and exactly one correct answer; allow source provenance to be absent for original QGenAI items.
- [x] Build database rows from the record's exam/subject/difficulty, keeping existing source-ID duplicate lookup behavior.
- [x] Make reruns safe: completed records are skipped; create new questions inactive/draft, insert their four options, then mark them active/validated; detect and safely complete an interrupted record.
- [x] Keep writes behind `--import`; report input path, records, invalid rows, existing IDs, planned inserts, and group totals.

**Operational check:** Run with the legacy GATE CSE input and with a small read-only preview of the supplemental file. Confirm the default invocation makes no writes and the preview resolves all master data.

### Task 2: Prepare the GATE additions

**Files:**
- Create/extend: `datasets/question_bank/supplemental_questions.json`

**Interfaces:**
- Each record matches the fields consumed by Task 1 and has a stable ID prefixed `QGENAI_GATE_`.

- [x] Add 13 Easy and 23 Hard GATE Computer Science items across its active topics; add 25 items at each difficulty for General Aptitude and Mathematics.
- [x] Use official current GATE syllabus topics for these subjects; write original items, with explanations and four distinct options.
- [x] Keep GATE additions to 186 records total; preserve the existing 26 Medium GATE Computer Science questions.

**Content check:** Group the new records and confirm counts of 13/0/23 for GATE Computer Science, 25/25/25 for General Aptitude, and 25/25/25 for Mathematics.

### Task 3: Prepare the JEE additions

**Files:**
- Extend: `datasets/question_bank/supplemental_questions.json`

**Interfaces:**
- Each record uses the Task 1 schema and has a stable ID prefixed `QGENAI_JEE_`.

- [x] Add 25 questions per difficulty for Chemistry and Mathematics, and 24 per difficulty for Physics, balanced across active subject topics.
- [x] Use official current JEE syllabus topics; keep calculations, units, options, answer keys, and explanations internally consistent.
- [x] Add exactly 222 JEE records.

**Content check:** Confirm JEE Chemistry and Mathematics counts are 25/25/25 and Physics additions are 24/24/24.

### Task 4: Prepare the NEET additions

**Files:**
- Extend: `datasets/question_bank/supplemental_questions.json`

**Interfaces:**
- Each record uses the Task 1 schema and has a stable ID prefixed `QGENAI_NEET_`.

- [x] Add 18 Easy, 12 Medium, and 25 Hard Biology questions; add 25 per difficulty for Chemistry and Physics, balanced across active subject topics.
- [x] Use official current NEET syllabus topics; explain the correct reasoning without ambiguous distractors or unsupported facts.
- [x] Add exactly 205 NEET records.

**Content check:** Confirm NEET Biology additions are 18/12/25 and Chemistry and Physics additions are each 25/25/25.

### Task 5: Review the complete staging set

**Files:**
- Review: `datasets/question_bank/supplemental_questions.json`

- [x] Confirm valid JSON with exactly 613 records and unique IDs.
- [x] Review every record structurally for options, answer-key alignment, explanations and topic; use independent content reviews to identify and repair unclear, repeated, miskeyed, or misclassified items.
- [x] Confirm all 27 final groups will land between 25 and 30 using the agreed existing live counts plus the staged additions.
- [x] Run the importer's dry-run or an equivalent read-only Supabase preflight; resolve all validation or master-data errors before importing.

### Task 6: Import and read back live counts

**Files:**
- No additional files; use the reviewed file and existing backend environment.

- [x] Import with the staging importer, or use transactional Supabase MCP SQL when local host resolution prevents the importer connection.
- [x] Read back active validated counts grouped by exam, subject, and difficulty.
- [x] Confirm 25–30 in every group and 676 total; if any insert or group fails, report the observed state and repair only the supplemental rows using their stable IDs.
- [x] Report changed files, final group counts, and any remaining issues.


## Execution note

The local importer syntax/help checks passed. Its live dry-run could not resolve the Supabase hostname, so active masters and duplicate IDs were preflighted through Supabase MCP, followed by transactional batch import and grouped live-count verification. Independent reviews led to corrections in GATE, JEE, and NEET content before the final import.
