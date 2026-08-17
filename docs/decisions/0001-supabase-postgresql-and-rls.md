# ADR 0001: Supabase PostgreSQL with FastAPI as the data boundary

## Decision

Use Supabase-managed PostgreSQL for QGenAI application data. Supabase Auth owns authentication identities. The public `profiles` table references `auth.users(id)` and contains only application-level profile data.

Use one shared relational schema for all exam profiles. Protect application data with PostgreSQL Row Level Security (RLS), while FastAPI remains responsible for API validation, authorization decisions, response shaping, and secret handling.

## Why

QGenAI has connected data: a user practises questions in a topic belonging to a subject belonging to an exam. PostgreSQL foreign keys and constraints make these relationships reliable. Supabase provides managed PostgreSQL, Auth, and future Storage without requiring a database server to be maintained during early development.

## Consequences

- React does not receive database credentials with elevated permissions.
- Correct answers are never directly readable through browser table access.
- The backend will later use safe server-side credentials configured in environment variables; none are created in this phase.
- PostgreSQL migrations are the source of truth for database changes.
- Exam profiles are configuration records, not separate databases or codebases.

## RLS reference

The policy syntax and `auth.uid()` ownership approach were checked against the official [Supabase RLS documentation](https://supabase.com/docs/guides/database/postgres/row-level-security) and [Supabase user-management guidance](https://supabase.com/docs/guides/auth/managing-user-data).
