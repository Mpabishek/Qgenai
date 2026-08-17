-- QGenAI Phase 4 database foundation.
-- Apply through the Supabase CLI or Supabase SQL Editor only after a project is connected.
-- This migration intentionally contains no seed syllabus data, student data, or credentials.

begin;

create extension if not exists pgcrypto;

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- Authentication identity remains in auth.users. This public profile holds only app data.
create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint profiles_display_name_not_blank check (
    display_name is null or char_length(btrim(display_name)) > 0
  )
);

create table public.exam_profiles (
  id uuid primary key default gen_random_uuid(),
  exam_code text not null,
  exam_name text not null,
  description text,
  configuration_version text not null default 'unverified',
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint exam_profiles_code_not_blank check (char_length(btrim(exam_code)) > 0),
  constraint exam_profiles_name_not_blank check (char_length(btrim(exam_name)) > 0),
  constraint exam_profiles_code_unique unique (exam_code),
  constraint exam_profiles_id_code_unique unique (id, exam_code)
);

create table public.exam_subjects (
  id uuid primary key default gen_random_uuid(),
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  subject_code text not null,
  subject_name text not null,
  description text,
  sort_order integer not null default 0 check (sort_order >= 0),
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint exam_subjects_code_not_blank check (char_length(btrim(subject_code)) > 0),
  constraint exam_subjects_name_not_blank check (char_length(btrim(subject_name)) > 0),
  constraint exam_subjects_profile_code_unique unique (exam_profile_id, subject_code),
  constraint exam_subjects_id_profile_unique unique (id, exam_profile_id)
);

create table public.topics (
  id uuid primary key default gen_random_uuid(),
  exam_profile_id uuid not null,
  exam_subject_id uuid not null,
  topic_code text not null,
  topic_name text not null,
  description text,
  sort_order integer not null default 0 check (sort_order >= 0),
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint topics_code_not_blank check (char_length(btrim(topic_code)) > 0),
  constraint topics_name_not_blank check (char_length(btrim(topic_name)) > 0),
  constraint topics_subject_code_unique unique (exam_subject_id, topic_code),
  constraint topics_subject_belongs_to_profile foreign key (exam_subject_id, exam_profile_id)
    references public.exam_subjects(id, exam_profile_id) on delete restrict,
  constraint topics_id_subject_profile_unique unique (id, exam_subject_id, exam_profile_id)
);

create table public.exam_question_types (
  id uuid primary key default gen_random_uuid(),
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  type_code text not null,
  display_name text not null,
  description text,
  sort_order integer not null default 0 check (sort_order >= 0),
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint exam_question_types_code_not_blank check (char_length(btrim(type_code)) > 0),
  constraint exam_question_types_name_not_blank check (char_length(btrim(display_name)) > 0),
  constraint exam_question_types_profile_code_unique unique (exam_profile_id, type_code),
  constraint exam_question_types_id_profile_unique unique (id, exam_profile_id)
);

create table public.exam_difficulty_levels (
  id uuid primary key default gen_random_uuid(),
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  difficulty_code text not null,
  display_name text not null,
  rank integer not null check (rank > 0),
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint exam_difficulty_levels_code_not_blank check (char_length(btrim(difficulty_code)) > 0),
  constraint exam_difficulty_levels_name_not_blank check (char_length(btrim(display_name)) > 0),
  constraint exam_difficulty_levels_profile_code_unique unique (exam_profile_id, difficulty_code),
  constraint exam_difficulty_levels_profile_rank_unique unique (exam_profile_id, rank),
  constraint exam_difficulty_levels_id_profile_unique unique (id, exam_profile_id)
);

create table public.questions (
  id uuid primary key default gen_random_uuid(),
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  exam_subject_id uuid not null,
  topic_id uuid not null,
  question_type_id uuid not null,
  difficulty_level_id uuid not null,
  question_text text not null,
  answer_key jsonb not null default '{}'::jsonb,
  explanation text,
  question_status text not null default 'draft' check (
    question_status in ('draft', 'validated', 'archived')
  ),
  active boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint questions_text_not_blank check (char_length(btrim(question_text)) > 0),
  constraint questions_answer_key_is_object check (jsonb_typeof(answer_key) = 'object'),
  constraint questions_topic_belongs_to_subject_and_profile foreign key (topic_id, exam_subject_id, exam_profile_id)
    references public.topics(id, exam_subject_id, exam_profile_id) on delete restrict,
  constraint questions_type_belongs_to_profile foreign key (question_type_id, exam_profile_id)
    references public.exam_question_types(id, exam_profile_id) on delete restrict,
  constraint questions_difficulty_belongs_to_profile foreign key (difficulty_level_id, exam_profile_id)
    references public.exam_difficulty_levels(id, exam_profile_id) on delete restrict,
  constraint questions_id_profile_unique unique (id, exam_profile_id)
);

create table public.question_options (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null references public.questions(id) on delete cascade,
  option_order integer not null check (option_order > 0),
  option_text text not null,
  is_correct boolean not null default false,
  created_at timestamptz not null default now(),
  constraint question_options_text_not_blank check (char_length(btrim(option_text)) > 0),
  constraint question_options_question_order_unique unique (question_id, option_order),
  constraint question_options_id_question_unique unique (id, question_id)
);

create table public.practice_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  exam_subject_id uuid,
  topic_id uuid,
  requested_question_type_id uuid,
  requested_difficulty_level_id uuid,
  question_count integer not null default 0 check (question_count >= 0),
  session_status text not null default 'in_progress' check (
    session_status in ('in_progress', 'completed', 'abandoned')
  ),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint practice_sessions_completed_after_started check (
    completed_at is null or completed_at >= started_at
  ),
  constraint practice_sessions_topic_requires_subject check (
    topic_id is null or exam_subject_id is not null
  ),
  constraint practice_sessions_subject_belongs_to_profile foreign key (exam_subject_id, exam_profile_id)
    references public.exam_subjects(id, exam_profile_id) on delete restrict,
  constraint practice_sessions_topic_belongs_to_subject_and_profile foreign key (topic_id, exam_subject_id, exam_profile_id)
    references public.topics(id, exam_subject_id, exam_profile_id) on delete restrict,
  constraint practice_sessions_type_belongs_to_profile foreign key (requested_question_type_id, exam_profile_id)
    references public.exam_question_types(id, exam_profile_id) on delete restrict,
  constraint practice_sessions_difficulty_belongs_to_profile foreign key (requested_difficulty_level_id, exam_profile_id)
    references public.exam_difficulty_levels(id, exam_profile_id) on delete restrict,
  constraint practice_sessions_id_user_profile_unique unique (id, user_id, exam_profile_id)
);

create table public.practice_attempts (
  id uuid primary key default gen_random_uuid(),
  practice_session_id uuid not null,
  user_id uuid not null,
  exam_profile_id uuid not null,
  question_id uuid not null,
  selected_option_id uuid,
  selected_answer_text text,
  is_correct boolean not null,
  time_taken_seconds integer check (time_taken_seconds is null or time_taken_seconds >= 0),
  answered_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  constraint practice_attempts_answer_recorded check (
    selected_option_id is not null or selected_answer_text is not null
  ),
  constraint practice_attempts_session_user_profile foreign key (practice_session_id, user_id, exam_profile_id)
    references public.practice_sessions(id, user_id, exam_profile_id) on delete restrict,
  constraint practice_attempts_question_profile foreign key (question_id, exam_profile_id)
    references public.questions(id, exam_profile_id) on delete restrict,
  constraint practice_attempts_option_belongs_to_question foreign key (selected_option_id, question_id)
    references public.question_options(id, question_id) on delete restrict,
  constraint practice_attempts_session_question_unique unique (practice_session_id, question_id)
);

create table public.recommendations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  exam_subject_id uuid,
  topic_id uuid,
  difficulty_level_id uuid,
  recommendation_type text not null,
  reason text not null,
  priority smallint not null default 3 check (priority between 1 and 5),
  recommendation_status text not null default 'active' check (
    recommendation_status in ('active', 'completed', 'dismissed', 'expired')
  ),
  expires_at timestamptz,
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint recommendations_type_not_blank check (char_length(btrim(recommendation_type)) > 0),
  constraint recommendations_reason_not_blank check (char_length(btrim(reason)) > 0),
  constraint recommendations_topic_requires_subject check (
    topic_id is null or exam_subject_id is not null
  ),
  constraint recommendations_subject_belongs_to_profile foreign key (exam_subject_id, exam_profile_id)
    references public.exam_subjects(id, exam_profile_id) on delete restrict,
  constraint recommendations_topic_belongs_to_subject_and_profile foreign key (topic_id, exam_subject_id, exam_profile_id)
    references public.topics(id, exam_subject_id, exam_profile_id) on delete restrict,
  constraint recommendations_difficulty_belongs_to_profile foreign key (difficulty_level_id, exam_profile_id)
    references public.exam_difficulty_levels(id, exam_profile_id) on delete restrict
);

create table public.generation_metadata (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null unique references public.questions(id) on delete cascade,
  provider_name text,
  model_identifier text,
  prompt_version text,
  generation_method text not null check (generation_method in ('ai', 'manual', 'import')),
  generation_status text not null check (generation_status in ('requested', 'completed', 'failed')),
  validation_status text not null default 'pending' check (
    validation_status in ('pending', 'passed', 'failed')
  ),
  generated_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.difficulty_assessments (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null references public.questions(id) on delete cascade,
  exam_profile_id uuid not null,
  assessment_method text not null,
  predicted_difficulty_level_id uuid not null,
  confidence numeric(5,4),
  method_version text not null,
  created_at timestamptz not null default now(),
  constraint difficulty_assessments_method_not_blank check (char_length(btrim(assessment_method)) > 0),
  constraint difficulty_assessments_confidence_range check (
    confidence is null or confidence between 0 and 1
  ),
  constraint difficulty_assessments_unique_method_version unique (question_id, assessment_method, method_version),
  constraint difficulty_assessments_question_profile foreign key (question_id, exam_profile_id)
    references public.questions(id, exam_profile_id) on delete restrict,
  constraint difficulty_assessments_level_same_profile foreign key (predicted_difficulty_level_id, exam_profile_id)
    references public.exam_difficulty_levels(id, exam_profile_id) on delete restrict
);

create table public.study_materials (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  exam_profile_id uuid not null references public.exam_profiles(id) on delete restrict,
  exam_subject_id uuid,
  topic_id uuid,
  original_file_name text not null,
  storage_path text not null,
  mime_type text not null,
  file_size_bytes bigint,
  processing_status text not null default 'pending' check (
    processing_status in ('pending', 'processing', 'processed', 'failed')
  ),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint study_materials_file_name_not_blank check (char_length(btrim(original_file_name)) > 0),
  constraint study_materials_storage_path_not_blank check (char_length(btrim(storage_path)) > 0),
  constraint study_materials_mime_type_not_blank check (char_length(btrim(mime_type)) > 0),
  constraint study_materials_file_size_nonnegative check (
    file_size_bytes is null or file_size_bytes >= 0
  ),
  constraint study_materials_topic_requires_subject check (
    topic_id is null or exam_subject_id is not null
  ),
  constraint study_materials_storage_path_unique unique (storage_path),
  constraint study_materials_subject_belongs_to_profile foreign key (exam_subject_id, exam_profile_id)
    references public.exam_subjects(id, exam_profile_id) on delete restrict,
  constraint study_materials_topic_belongs_to_subject_and_profile foreign key (topic_id, exam_subject_id, exam_profile_id)
    references public.topics(id, exam_subject_id, exam_profile_id) on delete restrict,
  constraint study_materials_id_user_unique unique (id, user_id)
);

create table public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  study_material_id uuid not null,
  user_id uuid not null,
  chunk_order integer not null check (chunk_order >= 0),
  page_number integer check (page_number is null or page_number > 0),
  chunk_text text not null,
  chunk_metadata jsonb not null default '{}'::jsonb,
  embedding_reference text,
  created_at timestamptz not null default now(),
  constraint document_chunks_text_not_blank check (char_length(btrim(chunk_text)) > 0),
  constraint document_chunks_metadata_is_object check (jsonb_typeof(chunk_metadata) = 'object'),
  constraint document_chunks_material_user foreign key (study_material_id, user_id)
    references public.study_materials(id, user_id) on delete restrict,
  constraint document_chunks_material_order_unique unique (study_material_id, chunk_order)
);

create table public.source_references (
  id uuid primary key default gen_random_uuid(),
  question_id uuid not null references public.questions(id) on delete cascade,
  document_chunk_id uuid not null references public.document_chunks(id) on delete restrict,
  relevance_score numeric(5,4),
  source_excerpt text,
  created_at timestamptz not null default now(),
  constraint source_references_relevance_range check (
    relevance_score is null or relevance_score between 0 and 1
  ),
  constraint source_references_question_chunk_unique unique (question_id, document_chunk_id)
);

-- Indexes support the expected service queries and RLS owner checks without indexing every column.
create index questions_profile_subject_topic_active_idx
  on public.questions (exam_profile_id, exam_subject_id, topic_id, active);
create index question_options_question_idx on public.question_options (question_id);
create index practice_sessions_user_started_idx on public.practice_sessions (user_id, started_at desc);
create index practice_attempts_user_answered_idx on public.practice_attempts (user_id, answered_at desc);
create index practice_attempts_session_idx on public.practice_attempts (practice_session_id);
create index recommendations_user_profile_status_idx
  on public.recommendations (user_id, exam_profile_id, recommendation_status, priority);
create index study_materials_user_profile_idx on public.study_materials (user_id, exam_profile_id);
create index document_chunks_material_idx on public.document_chunks (study_material_id);
create index source_references_chunk_idx on public.source_references (document_chunk_id);

create trigger profiles_set_updated_at before update on public.profiles
  for each row execute function public.set_updated_at();
create trigger exam_profiles_set_updated_at before update on public.exam_profiles
  for each row execute function public.set_updated_at();
create trigger exam_subjects_set_updated_at before update on public.exam_subjects
  for each row execute function public.set_updated_at();
create trigger topics_set_updated_at before update on public.topics
  for each row execute function public.set_updated_at();
create trigger exam_question_types_set_updated_at before update on public.exam_question_types
  for each row execute function public.set_updated_at();
create trigger exam_difficulty_levels_set_updated_at before update on public.exam_difficulty_levels
  for each row execute function public.set_updated_at();
create trigger questions_set_updated_at before update on public.questions
  for each row execute function public.set_updated_at();
create trigger practice_sessions_set_updated_at before update on public.practice_sessions
  for each row execute function public.set_updated_at();
create trigger recommendations_set_updated_at before update on public.recommendations
  for each row execute function public.set_updated_at();
create trigger study_materials_set_updated_at before update on public.study_materials
  for each row execute function public.set_updated_at();

-- The browser receives only narrowly granted, RLS-filtered data. FastAPI remains
-- the write boundary and must never return questions.answer_key or is_correct.
revoke all on all tables in schema public from anon, authenticated;

grant select, insert, update on public.profiles to authenticated;
grant select on public.exam_profiles, public.exam_subjects, public.topics,
  public.exam_question_types, public.exam_difficulty_levels to authenticated;
grant select on public.practice_sessions, public.practice_attempts,
  public.recommendations, public.study_materials to authenticated;
grant update on public.recommendations to authenticated;

alter table public.profiles enable row level security;
alter table public.exam_profiles enable row level security;
alter table public.exam_subjects enable row level security;
alter table public.topics enable row level security;
alter table public.exam_question_types enable row level security;
alter table public.exam_difficulty_levels enable row level security;
alter table public.questions enable row level security;
alter table public.question_options enable row level security;
alter table public.practice_sessions enable row level security;
alter table public.practice_attempts enable row level security;
alter table public.recommendations enable row level security;
alter table public.generation_metadata enable row level security;
alter table public.difficulty_assessments enable row level security;
alter table public.study_materials enable row level security;
alter table public.document_chunks enable row level security;
alter table public.source_references enable row level security;

create policy "profiles_select_own"
  on public.profiles for select to authenticated
  using ((select auth.uid()) = id);
create policy "profiles_insert_own"
  on public.profiles for insert to authenticated
  with check ((select auth.uid()) = id);
create policy "profiles_update_own"
  on public.profiles for update to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

create policy "active_exam_profiles_readable"
  on public.exam_profiles for select to authenticated
  using (active);
create policy "active_exam_subjects_readable"
  on public.exam_subjects for select to authenticated
  using (active and exists (
    select 1 from public.exam_profiles profile
    where profile.id = exam_profile_id and profile.active
  ));
create policy "active_topics_readable"
  on public.topics for select to authenticated
  using (active and exists (
    select 1 from public.exam_subjects subject
    join public.exam_profiles profile on profile.id = subject.exam_profile_id
    where subject.id = exam_subject_id and subject.active and profile.active
  ));
create policy "active_question_types_readable"
  on public.exam_question_types for select to authenticated
  using (active and exists (
    select 1 from public.exam_profiles profile
    where profile.id = exam_profile_id and profile.active
  ));
create policy "active_difficulty_levels_readable"
  on public.exam_difficulty_levels for select to authenticated
  using (active and exists (
    select 1 from public.exam_profiles profile
    where profile.id = exam_profile_id and profile.active
  ));

create policy "practice_sessions_select_own"
  on public.practice_sessions for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "practice_attempts_select_own"
  on public.practice_attempts for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "recommendations_select_own"
  on public.recommendations for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "recommendations_update_own"
  on public.recommendations for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);
create policy "study_materials_select_own"
  on public.study_materials for select to authenticated
  using ((select auth.uid()) = user_id);

commit;
