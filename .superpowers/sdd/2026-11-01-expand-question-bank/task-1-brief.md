### Task 1: Generalize the staging importer

**Files:**
- Modify: `backend/scripts/import_gate_staging.py`
- Preserve as the default input: `datasets/gate/gate_40_staging_clean.json`

**Interfaces:**
- CLI: `python backend/scripts/import_gate_staging.py [--input PATH] [--import]`
- `--input` selects any staging JSON with a top-level `records` list; when omitted, retain the existing GATE CSE path.
- `--import` enables writes; omitting it validates and reports only.

- [ ] Replace the exact-40-record loader with generic record-list loading while preserving the legacy GATE CSE default.
- [ ] Resolve each record's active exam, subject, MCQ type, difficulty, and topic from Supabase; reject unknown, inactive, or mismatched master data before writes.
- [ ] Validate nonblank stable IDs, question text, explanation, four distinct options, and exactly one correct answer; allow source provenance to be absent for original QGenAI items.
- [ ] Build database rows from the record's exam/subject/difficulty, keeping existing source-ID duplicate lookup behavior.
- [ ] Make reruns safe: completed records are skipped; create new questions inactive/draft, insert their four options, then mark them active/validated; detect and safely complete an interrupted record.
- [ ] Keep writes behind `--import`; report input path, records, invalid rows, existing IDs, planned inserts, and group totals.

**Operational check:** Run with the legacy GATE CSE input and with a small read-only preview of the supplemental file. Confirm the default invocation makes no writes and the preview resolves all master data.

