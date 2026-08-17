# QGenAI Database Design

## Purpose

This document describes the Phase 4 PostgreSQL model. The database is not connected to Supabase yet, and the migration has not been applied to a remote project. It contains structure only—no official syllabus content, questions, students, practice attempts, or AI output.

## The simple picture

```text
Supabase Auth user
└── Profile
    ├── Practice session → Practice attempts → Question
    ├── Study material → Document chunks
    └── Recommendations

Exam profile → Exam subject → Topic → Question
Question → Options / Generation metadata / Difficulty assessments / Source references
```

For example, a future configuration can represent `JEE → Physics → Kinematics`. A question stores all three IDs. Composite foreign keys ensure that it cannot accidentally point to a JEE topic while claiming to belong to GATE.

## Multi-exam configuration

`exam_profiles` is the shared list of examinations. Each record has a stable code, name, configuration version, and active flag. `exam_subjects`, `topics`, `exam_question_types`, and `exam_difficulty_levels` belong to an exam profile.

The schema contains no `jee_questions`, `neet_questions`, `gate_questions`, or `upsc_questions` tables. The same question and practice tables work for every exam profile.

The migration deliberately inserts no rows—not even the four exam names—because configuration data must be verified and labelled before use. Later development testing may add only clearly labelled `DEVELOPMENT TEST DATA` records.

## Core entities

| Entity | Why it exists | MVP use |
|---|---|---|
| `profiles` | Stores an app display name for a Supabase Auth user; never stores passwords | Yes |
| `exam_profiles` | Defines an examination configuration | Yes |
| `exam_subjects`, `topics` | Builds an exam-specific learning hierarchy | Yes |
| `exam_question_types`, `exam_difficulty_levels` | Makes types and levels configurable per examination | Yes |
| `questions`, `question_options` | Stores question content and answer data | Yes |
| `practice_sessions`, `practice_attempts` | Records real practice activity and answers | Yes |
| `recommendations` | Reserves an explainable recommendation record | Later MVP stage |
| `generation_metadata` | Records non-secret AI generation traceability | Later |
| `difficulty_assessments` | Stores rule/model outcomes and confidence later | Later |
| `study_materials`, `document_chunks`, `source_references` | Reserves RAG grounding relationships | Advanced |

## Correct-answer protection

The database needs `questions.answer_key` for non-MCQ answers and `question_options.is_correct` for MCQs. They are not browser fields.

There is deliberately no `authenticated` read permission or RLS policy for `questions` and `question_options`. Later FastAPI practice routes will retrieve the data server-side, return a sanitized question schema, accept an answer, and only then reveal the result. The frontend must never query options directly.

## Performance: source of truth first

`practice_attempts` is the source of truth. A future performance screen should initially calculate accuracy, counts, average time, and last-practiced time from real attempts.

No `performance` table is created in this migration. That prevents premature duplicated totals and fake statistics. If calculations become slow with genuine usage, a later migration can add a clearly named `performance_summaries` cache containing only derived values and a `calculated_at` timestamp.

## Integrity and deletion choices

- Primary keys identify every record.
- Unique constraints prevent duplicate exam codes, subject codes within an exam, topic codes within a subject, question-type codes per exam, difficulty ranks per exam, option positions, and duplicate question attempts in one session.
- Composite foreign keys keep a topic, question type, difficulty, question, session, and attempt within one exam profile.
- Exam configuration uses `on delete restrict`; records should be deactivated rather than erased because history may depend on them.
- Deleting an Auth user cascades to their profile and private activity.
- A practice session with attempts cannot be deleted accidentally because attempts reference it with `restrict`.
- A source document cannot be removed while a source reference needs one of its chunks. A future data-retention workflow must make that decision explicitly.

## Planned indexes

Only expected query paths are indexed:

- Questions by exam, subject, topic, and active state
- Practice sessions and attempts by user and time
- Attempts by session
- Recommendations by user, exam, status, and priority
- Study materials by user and exam
- Document chunks and source references by their parent

Primary keys and unique constraints already create their own indexes. Indexing every column would make inserts and updates slower without helping normal QGenAI queries.

## RLS strategy

RLS is enabled on every application table.

- A logged-in user can read and maintain only their own profile.
- Authenticated users can read only active exam configuration records.
- A logged-in user can read only their own sessions, attempts, recommendations, and study-material records.
- Question banks, correct answers, generation metadata, assessments, document chunks, and source references have no browser-facing grants or policies. FastAPI remains their controlled service boundary.
- No client can directly create practice attempts, recommendations, questions, or study materials in this phase. Those writes will be introduced through validated FastAPI routes in later phases.

RLS is database-level protection. It does not rely on hiding data in a React component.

## Migration strategy

Migration: `20260816000100_phase_4_database_foundation.sql`

It creates extensions, tables, constraints, indexes, timestamp triggers, grants, and RLS policies inside one transaction. If a statement fails, PostgreSQL rolls back the whole migration.

Before applying it, create/connect a Supabase project and use its preferred migration workflow. The repository has no Supabase CLI configuration, credentials, or remote project connection, so this phase does not claim that the schema exists remotely.

Rollback is intentionally a separate, reviewed migration. Dropping all tables automatically would be unsafe once genuine user data exists.

## Future pgvector decision

`document_chunks` currently has an `embedding_reference` text field only. The migration does not enable `pgvector` or create vector indexes. Add that extension in the future RAG phase, after embedding model dimensions and retrieval requirements are chosen.
