# Question Bank Coverage Design

## Intent

Bring QGenAI's live MCQ bank to at least 25 questions at each of Easy, Medium, and Hard for every currently configured exam-subject combination, while keeping the question set reviewable and repeatably importable from the repository.

## Current state

The live QGenAI Supabase project has nine active exam-subject combinations:

- GATE: Computer Science, General Aptitude, Mathematics
- JEE: Chemistry, Mathematics, Physics
- NEET: Biology, Chemistry, Physics

The live bank currently has 63 active, validated questions: GATE Computer Science (12 Easy, 26 Medium, 2 Hard), JEE Physics (1 each at Easy, Medium, and Hard), and NEET Biology (7 Easy, 13 Medium, 0 Hard). The other six combinations have no questions. The configured topics already cover the listed subjects and can be reused; no schema change is needed.

## Goals

- End with 25–30 active, validated MCQs in each of the 27 exam-subject-difficulty groups.
- Add 613 original questions, for 676 total, preserving the existing 26 GATE Computer Science Medium questions.
- Give every question exactly four options, one correct answer, a useful explanation, and an existing active topic in the correct subject.
- Keep the additional content in a reviewable repository data file and import it through a safe, repeatable script.
- Make the questions available in the existing QGenAI app after import.

## Non-goals

- Change the practice UI, question selection behavior, exam list, subject list, difficulty levels, database schema, or RLS policies.
- Generate questions at runtime with an AI provider.
- Replace, edit, deactivate, or reclassify any existing questions.
- Add other exams or subject combinations beyond the nine currently configured.

## Exact target

The target is 25 in each group except GATE Computer Science Medium, which already has 26 and remains at 26. This yields 675 questions as the minimum for 27 groups, plus the existing extra GATE Computer Science Medium question, for 676 total.

| Exam | Subject | Existing Easy / Medium / Hard | New Easy / Medium / Hard | Final Easy / Medium / Hard |
|---|---|---:|---:|---:|
| GATE | Computer Science | 12 / 26 / 2 | 13 / 0 / 23 | 25 / 26 / 25 |
| GATE | General Aptitude | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| GATE | Mathematics | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| JEE | Chemistry | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| JEE | Mathematics | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| JEE | Physics | 1 / 1 / 1 | 24 / 24 / 24 | 25 / 25 / 25 |
| NEET | Biology | 7 / 13 / 0 | 18 / 12 / 25 | 25 / 25 / 25 |
| NEET | Chemistry | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| NEET | Physics | 0 / 0 / 0 | 25 / 25 / 25 | 25 / 25 / 25 |
| **Total** |  | **63** | **613** | **676** |

## Content and quality

Write original questions aligned to each combination's existing topic list and the relevant exam syllabus. Spread questions across the active topics instead of concentrating them in one topic. Do not copy past-paper or commercial-bank wording. Every item is a single-answer MCQ with four distinct options, a clear answer, and an explanation that shows the reasoning or calculation. Difficulty labels should reflect the expected work: direct recall or one-step use for Easy, connected concepts or routine multi-step work for Medium, and substantial reasoning or multi-step application for Hard. Use consistent units, notation, and unambiguous wording.

## Data and import approach

Use one supplemental JSON staging set for the 613 new records, with an exam code, subject, topic name, difficulty, stable unique question ID, question text, four ordered options, and explanation. Mark the records as original QGenAI content and leave external-source fields empty rather than inventing provenance.

Generalize `backend/scripts/import_gate_staging.py` into a supplemental importer that resolves exam, subject, MCQ type, difficulty, and active topic from each record. Keep dry-run as the default and require an explicit `--import` flag to write. Preserve the current source-ID duplicate protection, fail the import before writing if a record is invalid or a referenced master row is missing, and insert questions and their options using the existing schema. Do not store service-role credentials outside the existing backend environment file or expose them to the frontend.

The repository staging set is the reviewable source of truth. After the data and importer are ready, load the supplemental set into the existing QGenAI Supabase project, then read back grouped counts to confirm every configured combination has at least 25 active validated questions at each difficulty and that the total is 676.

## Approaches considered

1. **Repository files only:** easy to inspect, but questions remain unavailable in the app until someone imports them.
2. **Direct database inserts only:** makes questions available immediately, but leaves no dependable source set for review or later re-import.
3. **Reviewable data plus an idempotent importer and live import (selected):** makes the content reviewable, repeatable, and available in the app. It touches more project files, but matches the request to expand the project itself.

## Constraints and calls left to the builder

- Use the currently active exam-subject combinations and existing active topics found in Supabase at design time; if they have changed by implementation, stop and report the difference rather than silently changing scope.
- Preserve current rows and use stable supplemental IDs so a repeated import cannot duplicate questions.
- Keep the importer safe by default; only the explicitly approved import command writes to Supabase.
- Do not claim that the set is high quality merely because it meets the count. Review arithmetic, answer uniqueness, topic fit, clarity, and explanation consistency before import.

## Completion evidence

Provide the changed-file list and the grouped active/validated database counts after import. Report any group that misses the agreed range, along with the reason. Do not claim the live data changed unless the write and read-back both succeed.
