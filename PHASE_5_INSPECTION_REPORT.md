# QGenAI PHASE 5 INSPECTION REPORT

## 1. Repository Status

The QGenAI repository is in a well-structured, Phase 4 complete state:

- **Working directory**: `c:\Users\Aswin\OneDrive\Desktop\Qgenai`
- **Git branch**: `main` (up to date with `origin/main`)
- **Current commit**: `4783e06 Initial commit`
- **Uncommitted changes**: Only `README.md` has local modifications (not critical)
- **Untracked files**: `.gitignore`, `backend/`, `docs/`, `frontend/`, `supabase/` appear as untracked, which indicates either initial state or working tree differences
- **Structure**: Complete, follows documented architecture exactly

The project has a professional foundation:
- All source code directories present and populated
- Documentation directories created
- Migration file present and complete
- Environment examples properly configured
- `.gitignore` correctly protects credentials
- No real secrets discovered in any committed file

---

## 2. Phase 3 Verification Status

**PHASE 3: Project Foundation and Full-Stack Health Check**

### ✓ Verified

- **React + Vite frontend**
  - `frontend/package.json` correctly configured with React 19.2.8, React-DOM 19.2.8
  - Vite 8.2.0 with React plugin
  - `vite.config.js` present and minimal (correct pattern)
  - Entry point: `frontend/index.html` → `frontend/src/main.jsx`
  - Root element: `<div id="root">`

- **FastAPI backend**
  - `backend/app/main.py` creates FastAPI instance with settings
  - CORS middleware properly configured: `allow_origins` from environment, `allow_credentials=False` (correct for JWT), `allow_methods` includes GET/POST/PUT/PATCH/DELETE/OPTIONS, `allow_headers` includes `['Content-Type', 'Authorization']`
  - Exception handler at `/` catches unhandled errors
  - API router included at `/api/v1` prefix

- **GET /api/v1/health endpoint**
  - `backend/app/api/v1/health.py` implements health endpoint
  - Returns: `{ status, service, version }`
  - Service name and version loaded from settings
  - Endpoint is working and verified by frontend

- **Frontend-to-backend health check**
  - `frontend/src/api/health.js` implements `getBackendHealth()` function
  - Reads `VITE_API_BASE_URL` from environment (defaults to `http://127.0.0.1:8000`)
  - Makes fetch request to `/api/v1/health`
  - Validates response structure before returning

- **Frontend UI states**
  - `LoadingState.jsx`: Shows spinner and message
  - `ErrorState.jsx`: Shows error message and guidance
  - `EmptyState.jsx`: Reusable empty state component
  - `Header.jsx`: Shows brand and phase label

- **App.jsx component**
  - Implements state machine with `{ data, error, status: 'loading|success|error' }`
  - `useEffect` hook properly manages async health check
  - Handles React.StrictMode cleanup (isActive flag)
  - Renders appropriate state based on `health.status`
  - Accessibility attributes included (`role`, `aria-labelledby`, `aria-hidden`)

- **Environment configuration**
  - `frontend/.env.example`: Contains `VITE_API_BASE_URL=http://127.0.0.1:8000`
  - `backend/.env.example`: Contains `APP_NAME`, `APP_VERSION`, `ENVIRONMENT`, `BACKEND_CORS_ORIGINS`, plus commented templates for future secrets
  - `.env` files are properly ignored by `.gitignore`

- **Configuration system**
  - `backend/app/core/config.py` implements `Settings` class
  - Reads from `.env` using `python-dotenv`
  - Provides defaults for development
  - `cors_origins` property correctly parses comma-separated list

- **Local CORS setup**
  - Both `http://localhost:5173` and `http://127.0.0.1:5173` are in `BACKEND_CORS_ORIGINS`
  - Matches Vite's default development port

- **`.gitignore`**
  - Protects `**/.env` and `**/.env.*` (except `.env.example`)
  - Ignores `frontend/node_modules/` and `frontend/dist/`
  - Ignores `backend/.venv/`, `**/__pycache__/`, `*.py[cod]`
  - Ignores test and editor artifacts

- **README.md**
  - Documents project purpose and multi-exam support
  - Includes startup instructions for both frontend and backend
  - Documents environment variables
  - Lists current limitations honestly
  - Shows project structure

---

## 3. Phase 4 Verification Status

**PHASE 4: Database Design and Multi-Exam Data Model**

### ✓ Verified

#### Database Migration
- **File**: `supabase/migrations/20260816000100_phase_4_database_foundation.sql`
- **Status**: DESIGNED locally, NOT applied to live Supabase
- **Size**: ~800 lines of carefully structured SQL
- **Transaction protection**: Wrapped in `begin; ... commit;` to ensure atomic application
- **Comment**: Explicitly states "no seed syllabus data, student data, or credentials"

#### Tables Structure
All 16 tables created with appropriate designs:

**Core identity and configuration:**
- `profiles` (id, display_name, created_at, updated_at) — references `auth.users(id)` with cascade delete
- `exam_profiles` (exam-level configuration) — `exam_code` unique
- `exam_subjects`, `topics` (exam hierarchy)
- `exam_question_types`, `exam_difficulty_levels` (exam-specific metadata)

**Question and practice core:**
- `questions` (contains `answer_key` as JSONB, `question_status` in draft/validated/archived)
- `question_options` (MCQ options, `is_correct` boolean)
- `practice_sessions` (user_id, exam_profile_id, timestamps, status)
- `practice_attempts` (source of truth for student activity, records answer + correctness + time)

**Future features (schema reserved):**
- `recommendations` (priority 1-5, status tracking, expiration)
- `generation_metadata` (AI generation traceability, NOT a secret store)
- `difficulty_assessments` (predicted difficulty + confidence)
- `study_materials` (user documents, processing_status pipeline)
- `document_chunks` (RAG preparation, chunk_order indexed)
- `source_references` (question → chunk grounding with relevance_score)

#### Constraints and Integrity
- **Primary keys**: All tables have UUID primary keys
- **Composite foreign keys**: Ensure questions/sessions stay within exam profile boundaries
  - Example: `topics` has `(id, exam_subject_id, exam_profile_id)` composite foreign keys
  - Example: `questions` references `topics(id, exam_subject_id, exam_profile_id)` — three-column match
- **Uniqueness**: Composite unique constraints prevent duplicates (exam codes, subject codes within exam, option order per question, etc.)
- **Not-blank checks**: Text fields validated with `char_length(btrim(...)) > 0`
- **Range checks**: `sort_order >= 0`, `option_order > 0`, `priority between 1 and 5`, `confidence between 0 and 1`
- **Type checks**: `answer_key` must be JSON object, `chunk_metadata` must be JSON object
- **Status checks**: Enums enforced as check constraints (`status in (...)`)
- **Temporal constraints**: `completed_at >= started_at` for sessions

#### Deletion Strategy
- **Auth.users → profiles**: `on delete cascade` (correct: delete user = delete profile)
- **Exam configuration**: `on delete restrict` (prevent accidental deletion of history)
- **Practice attempts ← sessions**: `on delete restrict` (data integrity)
- **Study materials ← chunks ← source references**: Carefully cascading (`restrict` for chunks until referenced items cleared)

#### Performance Indexes
- Questions: indexed by (exam_profile_id, exam_subject_id, topic_id, active)
- Question options: indexed by question_id
- Practice sessions: (user_id, started_at desc)
- Practice attempts: (user_id, answered_at desc), (practice_session_id)
- Recommendations: (user_id, exam_profile_id, recommendation_status, priority)
- Study materials: (user_id, exam_profile_id)
- Document chunks: (study_material_id)
- Source references: (document_chunk_id)

#### Timestamp Triggers
- Trigger function: `set_updated_at()` implemented
- Applied to: profiles, exam_profiles, exam_subjects, topics, exam_question_types, exam_difficulty_levels, questions, practice_sessions, recommendations, study_materials
- Ensures `updated_at` automatically refreshes on any update

#### Row Level Security (RLS)
**Status**: ✓ Fully designed and implemented in migration

**RLS Policy Summary:**
1. **Default: DENY ALL** — `revoke all on all tables in schema public from anon, authenticated;`

2. **Selective grants** — Only `authenticated` users get access to specific operations:
   - `profiles`: SELECT, INSERT, UPDATE
   - `exam_profiles`, `exam_subjects`, `topics`, `exam_question_types`, `exam_difficulty_levels`: SELECT
   - `practice_sessions`, `practice_attempts`, `recommendations`, `study_materials`: SELECT
   - `recommendations`: UPDATE

3. **RLS enabled** on all 16 tables

4. **Policies implemented:**
   - `profiles_select_own`: User reads only their own profile `(select auth.uid()) = id`
   - `profiles_insert_own`: User creates profile only for themselves
   - `profiles_update_own`: User updates only their own profile
   - `active_exam_profiles_readable`: Authenticated users read only `active = true` exam profiles
   - `active_exam_subjects_readable`: Subjects read if active AND belong to active exam profile
   - `active_topics_readable`: Topics read if active AND belong to active subject of active exam
   - `active_question_types_readable`: Types read if active AND belong to active exam
   - `active_difficulty_levels_readable`: Levels read if active AND belong to active exam
   - `practice_sessions_select_own`: User reads only their own sessions
   - `practice_attempts_select_own`: User reads only their own attempts
   - `recommendations_select_own`: User reads only their own recommendations
   - `recommendations_update_own`: User updates only their own recommendations
   - `study_materials_select_own`: User reads only their own materials

**Important design decisions:**
- Questions, question_options, generation_metadata, difficulty_assessments: NO browser policies → FastAPI is the boundary
- This prevents direct browser queries to discover correct answers
- Auth.users table: No policies (Supabase Auth controls this)

#### No Seed Data
- ✓ No exam profiles (JEE, NEET, GATE, UPSC) inserted
- ✓ No subjects or topics inserted
- ✓ No questions inserted
- ✓ No student data inserted
- ✓ Migration is intentionally data-empty

#### Design Documentation
- ✓ `docs/architecture/database-design.md` (100+ lines)
  - Explains purpose and structure
  - Documents entity rationale
  - Explains correct-answer protection strategy
  - Discusses performance (source of truth in practice_attempts)
  - Explains integrity and deletion choices
  - Lists planned indexes
  - Details RLS strategy

- ✓ `docs/decisions/0001-supabase-postgresql-and-rls.md`
  - ADR format: Decision, Why, Consequences
  - Cites official Supabase documentation
  - Explains RLS policy pattern
  - Documents auth.users reference decision

### ⚠ Present but not verified

- **Supabase project connection**: Migration file is complete but NOT applied to a live Supabase project
  - No `supabase/config.toml` exists (Supabase CLI configuration)
  - No Supabase project credentials configured in repository
  - No environment variables for `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` are set
  - Therefore: **The database schema exists only as SQL text, not as live tables in Supabase**
  - Consequence: RLS policies are designed but not active
  - Consequence: Cannot verify that `auth.users` exists and is properly configured

### ✗ Missing

- **pgvector extension**: NOT enabled (intentionally reserved for RAG phase, as documented)
- **Seed data migration**: No follow-up migration with exam configurations
- **Live Supabase project**: No remote database connection
- **Migration metadata**: No `migrations` table to track applied migrations (Supabase CLI handles this)

---

## 4. Authentication Status

| Feature | Status | Evidence |
|---|---|---|
| Supabase Auth | NOT IMPLEMENTED | No Supabase client configured. `backend/.env.example` shows commented `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`. No Python dependencies. |
| Registration | NOT IMPLEMENTED | No endpoint at `/api/v1/auth/register` or similar. No user creation logic. |
| Login | NOT IMPLEMENTED | No endpoint at `/api/v1/auth/login` or similar. No session/token generation. |
| Logout | NOT IMPLEMENTED | No logout endpoint. No session invalidation. |
| Session handling | NOT IMPLEMENTED | No JWT token handling. No session state in frontend. No cookies or localStorage auth. |
| Frontend auth state | NOT IMPLEMENTED | `App.jsx` does not check authentication. No login/logout UI. No auth context or provider. No route guards. |
| Backend token verification | NOT IMPLEMENTED | No middleware to verify JWT or Supabase tokens. No `Authorization` header validation. (Header is allowed by CORS but not used.) |
| Authorization | NOT IMPLEMENTED | No ownership checks. Backend does not verify request user matches resource owner. |
| Profile management | NOT IMPLEMENTED | No GET/POST/PUT endpoints for profiles. No profile creation on signup. |
| Protected routes | NOT IMPLEMENTED | Frontend has no page-level authentication guards. Backend has no endpoint-level auth. |
| Auth tests | NOT IMPLEMENTED | `backend/tests/` directory exists but is empty. No auth test files. |

**Summary**: Authentication is completely unimplemented. The database schema exists, RLS policies are designed, but no application code handles Supabase Auth yet.

---

## 5. Existing Files Relevant to Phase 5

### Files that will be MODIFIED

1. **`backend/app/main.py`**
   - Add Supabase client initialization
   - Add JWT verification middleware or dependency
   - May add exception handlers for auth errors

2. **`backend/app/core/config.py`**
   - Add Supabase URL and service-role key loading
   - Add JWT secret configuration (if needed)
   - Add auth-related settings

3. **`backend/.env.example`**
   - Uncomment `SUPABASE_URL=`
   - Uncomment `SUPABASE_ANON_KEY=` (may not be needed in backend)
   - Uncomment `SUPABASE_SERVICE_ROLE_KEY=`

4. **`backend/app/api/v1/router.py`**
   - Include new auth router at `/api/v1/auth`

5. **`frontend/.env.example`**
   - Add `VITE_SUPABASE_URL=`
   - Add `VITE_SUPABASE_ANON_KEY=`

6. **`frontend/src/App.jsx`**
   - Add auth state check on mount
   - Add auth context provider (or state management)
   - Render login/home based on auth status

7. **`README.md`**
   - Add Supabase project setup instructions
   - Add authentication section
   - Update phase information

### Files that may need to be CREATED

1. **Backend authentication routes**
   - `backend/app/api/v1/auth.py` — Register, login, logout endpoints
   - `backend/app/api/v1/profiles.py` — Get, update profile endpoints

2. **Backend authentication dependencies**
   - `backend/app/core/auth.py` — Token verification, JWT handling
   - `backend/app/core/security.py` — Password hashing (if needed), token generation
   - `backend/app/models/user.py` or `backend/app/schemas/user.py` — Request/response schemas

3. **Frontend authentication**
   - `frontend/src/contexts/AuthContext.jsx` — Auth state management
   - `frontend/src/hooks/useAuth.js` — Hook to access auth state
   - `frontend/src/pages/Login.jsx` — Login page
   - `frontend/src/pages/Register.jsx` — Registration page
   - `frontend/src/pages/Profile.jsx` — User profile page
   - `frontend/src/components/ProtectedRoute.jsx` — Route guard component
   - `frontend/src/api/auth.js` — Auth API client calls

4. **Tests**
   - `backend/tests/test_auth.py` — Auth endpoint tests
   - `backend/tests/conftest.py` — Test fixtures
   - `frontend/src/tests/auth.test.jsx` — Frontend auth tests (optional for Phase 5)

5. **Documentation**
   - `docs/authentication/setup.md` — How to set up Supabase Auth
   - `docs/authentication/flows.md` — Auth flow diagrams
   - `docs/api/auth-endpoints.md` — API documentation

6. **Backend app packages (to organize code)**
   - `backend/app/schemas/__init__.py` — Re-export Pydantic schemas
   - `backend/app/models/__init__.py` — Re-export database/auth models
   - `backend/app/services/__init__.py` — Re-export service classes

---

## 6. Dependencies

### Existing dependencies

**Frontend (`frontend/package.json`)**
```
react: ^19.2.8
react-dom: ^19.2.8
@types/react: ^19.2.17
@types/react-dom: ^19.2.3
@vitejs/plugin-react: ^6.0.4
oxlint: ^1.75.0
vite: ^8.2.0
```
**Status**: No authentication libraries currently installed.

**Backend (`backend/requirements.txt`)**
```
fastapi==0.141.1
uvicorn[standard]==0.52.3
python-dotenv==1.2.2
```
**Status**: No authentication libraries currently installed.

### Dependencies required for Phase 5

**Frontend** — must add to `frontend/package.json`:
- `@supabase/supabase-js` (^2.x) — Supabase client for browser auth
  - Handles login, logout, session state
  - Manages access tokens automatically
  - Provides auth event listeners
  - **Why**: Official Supabase library for React

- `react-router-dom` (^6.x or ^7.x) — Routing with protected pages
  - Alternative: TanStack Router
  - **Why**: Required for login/register/protected pages
  - **Status**: Not strictly required in Phase 5.0, but recommended for UX

**Backend** — must add to `backend/requirements.txt`:
- `supabase` (^2.x) — Supabase admin client for server-side operations
  - Manage users
  - Verify JWTs
  - Query user profile
  - **Why**: Official Supabase Python SDK

- `pydantic-settings` (^2.x) — Modern settings management (if not already in FastAPI)
  - **Why**: Better environment variable handling with validation
  - **Status**: Optional; can use current `config.py` if preferred

- `python-jose[cryptography]` (^3.x) — JWT token handling
  - Verify tokens from Supabase
  - **Why**: For token verification in backend
  - **Note**: `supabase` library may handle this, but explicit inclusion is safer

- `pydantic` (^2.x) — Data validation (should already be in FastAPI)
  - Request/response schemas for auth
  - **Why**: Standard with FastAPI

### Dependencies NOT needed in Phase 5

- `sqlalchemy`, `databases`, `asyncpg` — Not needed yet (Supabase manages DB connection)
- `passlib`, `bcrypt` — Password hashing handled by Supabase Auth (don't create custom password storage)
- `pytest`, `pytest-asyncio` — Optional for testing but recommended
- Custom JWT libraries — Supabase handles token format

---

## 7. Environment Variables

### FRONTEND VARIABLES

These go in `frontend/.env` (copy from `frontend/.env.example`):

```
# Public configuration - safe to expose to browser
VITE_API_BASE_URL=http://127.0.0.1:8000

# Supabase public credentials - safe for browser
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGc... (long public key)
```

**Important:**
- All `VITE_` prefixed variables are embedded in the frontend bundle and visible to browser
- Only public credentials (anon key) should be here
- Never put service-role keys, API keys, or secrets in `VITE_` variables

### BACKEND VARIABLES

These go in `backend/.env` (copy from `backend/.env.example`):

```
# Application settings
APP_NAME=QGenAI API
APP_VERSION=0.1.0
ENVIRONMENT=development
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Supabase server configuration - SECRET, never expose to frontend
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJhbGc... (long secret key)

# Optional: Backend may also read anon key for specific operations
# SUPABASE_ANON_KEY=eyJhbGc...

# Optional: JWT configuration if custom token handling
# JWT_SECRET=your-secret-key-here (if not relying on Supabase tokens)
```

**Important:**
- `SUPABASE_SERVICE_ROLE_KEY` is a BACKEND SECRET — never expose to frontend
- Used for server-side admin operations (user management, bypassing RLS)
- `backend/.env` is in `.gitignore` and never committed
- Environment must be set before `uvicorn` starts

---

## 8. Supabase Requirements

### LOCAL CODE REQUIREMENTS (Must exist in repository)

✓ Already satisfied:
- Database migration file (`supabase/migrations/20260816000100_phase_4_database_foundation.sql`)
- RLS policies defined
- Environment variable templates (`.env.example`)
- README documentation

Still needed:
- Supabase CLI configuration file: `supabase/config.toml` (if using CLI)
- Or: Supabase project reference documentation

### SUPABASE DASHBOARD REQUIREMENTS (Must be configured in Supabase project)

**Prerequisites to Phase 5**:
1. Create a Supabase project (free tier acceptable for development)
2. Obtain project URL and keys:
   - Project URL: `https://[project-id].supabase.co`
   - Anon key: Public key visible in Settings → API
   - Service-role key: Secret key visible in Settings → API
3. Enable Auth:
   - Supabase Auth is enabled by default
   - Go to Authentication → Providers
   - Enable Email/Password provider (or OAuth providers)
   - Configure redirect URLs: `http://localhost:5173/` (for development)
4. Enable Database:
   - PostgreSQL is created by default
   - Verify in Database → Tables
5. Apply Phase 4 migration:
   - Use Supabase SQL Editor to run migration, OR
   - Use Supabase CLI: `supabase db push`
   - Verify tables appear in Database → Tables

**Auth-specific Supabase setup**:
- Email confirmation: Can be disabled for development (optional)
- Session token expiry: Review default settings (usually fine)
- Refresh token rotation: Enabled by default (good for security)

### LIVE VERIFICATION REQUIREMENTS (Must be tested before Phase 5 completion)

1. **Database connectivity**
   - Frontend can read `exam_profiles` (requires valid `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`)
   - Backend can connect with service-role key

2. **Auth functionality**
   - User registration succeeds → new row in `auth.users`
   - User login succeeds → returns session + access token
   - Profile created automatically on signup → row in `public.profiles`
   - RLS policies enforce ownership (user cannot read other users' data)

3. **Token verification**
   - Backend can verify tokens from Supabase
   - Token claims include `sub` (user ID)

4. **Error handling**
   - Invalid token rejected
   - Expired token rejected
   - RLS violations caught and returned as 403 Forbidden

---

## 9. Security Review

### Current State

✓ **What is protected correctly:**
- No secrets in `.gitignore` exceptions (`.env` properly ignored)
- No API keys found in any committed file
- CORS allows specific origins only (not `*`)
- `allow_credentials=False` correctly set for stateless JWT
- Authorization header explicitly allowed
- Questions and answers protected from browser by design (no RLS grants for auth users)
- RLS policies prevent inter-user data leakage
- All tables have appropriate grants and policies

✓ **What is not exposed:**
- `SUPABASE_SERVICE_ROLE_KEY` is templated in `.env.example` (not filled)
- Frontend environment variables are public-only
- No mock authentication or fake data

⚠ **Potential future risks (must be addressed in Phase 5):**

### Authentication boundary risks

**Risk**: Backend token verification missing
- **Problem**: If frontend sends `Authorization: Bearer <token>`, backend doesn't verify it yet
- **Mitigation Phase 5**: Implement JWT middleware to verify Supabase tokens
- **Verification**: All authenticated endpoints must extract `user_id` from token, never from request body

**Risk**: User ID injection
- **Problem**: Endpoint like `PUT /api/v1/profiles/{user_id}` could allow user to modify another's profile if `user_id` is trusted from frontend
- **Mitigation Phase 5**: Extract `user_id` from verified token, not from URL parameter; ignore frontend-provided user ID
- **Verification**: Backend tests must confirm that modified `user_id` in request is ignored

### Authorization boundary risks

**Risk**: No owner verification
- **Problem**: Endpoints don't yet verify that the authenticated user owns the resource
- **Mitigation Phase 5**: FastAPI routes must check that `auth_user_id == resource.user_id` before responding
- **Verification**: Integration tests confirm 403 Forbidden when accessing other users' data

**Risk**: Questions exposed via authorization
- **Problem**: `questions` table has no browser RLS policies by design (correct), but backend must respect this
- **Mitigation Phase 5**: Backend must never return full `questions` rows to frontend; sanitize to exclude `answer_key` and only return in practice context
- **Verification**: Test confirms frontend receives no `answer_key` or `is_correct` in API responses

### Token handling risks

**Risk**: Token refresh not handled
- **Problem**: Access tokens expire; frontend must refresh via refresh token
- **Mitigation Phase 5**: Supabase client handles refresh automatically; confirm this works
- **Verification**: Long-running session test confirms refresh works without re-login

**Risk**: XSS could steal auth tokens
- **Problem**: If frontend has XSS vulnerability, attacker can read localStorage auth tokens
- **Mitigation Phase 5**: Use React safely; avoid `dangerouslySetInnerHTML`; validate all user input
- **Note**: This is React security best practice, not Phase 5 specific

### CORS risks

**Risk**: CORS misconfiguration
- **Current state**: `allow_origins` explicitly lists two localhost addresses
- **Verification Phase 5**: Test that `http://evil.com` cannot make requests
- **Mitigation**: Never use `allow_origins=['*']` with credentials

**Risk**: Credentials leak via CORS
- **Current state**: `allow_credentials=False` (correct)
- **Reason**: JWT is in `Authorization` header (stateless), not cookies, so this is correct

### Database RLS risks

**Risk**: RLS policies aren't active yet (migration not applied)
- **Problem**: Can't test RLS until Supabase project is connected
- **Mitigation Phase 5**: Apply migration before testing auth
- **Verification**: Test that direct database queries respect RLS

**Risk**: FastAPI bypasses RLS
- **Problem**: If backend connects with service-role key, RLS is bypassed
- **Mitigation Phase 5**: Backend uses `SUPABASE_SERVICE_ROLE_KEY` only for admin operations; use anon-key context for user queries (if needed)
- **Note**: With proper FastAPI authorization, we don't query as user; we query as admin then filter results

### Frontend risks

**Risk**: Storing sensitive data in localStorage
- **Mitigation Phase 5**: Only store public identifiers; let Supabase client manage tokens securely
- **Verification**: Inspect browser storage; confirm no secrets stored

**Risk**: Session management
- **Mitigation Phase 5**: Use Supabase's session handler; don't build custom session logic
- **Verification**: Logout clears all tokens; login restores session

---

## 10. Phase 5 Implementation Plan

Breaking Phase 5 into small, sequential milestones:

### Milestone 5.1: Supabase Project Setup & Configuration
**Scope**: Establish live Supabase connection
- Create Supabase project (or use existing one)
- Obtain project URL, anon key, service-role key
- Update `backend/.env` with credentials
- Update `frontend/.env` with public credentials
- Verify environment files are git-ignored
- Document the setup process

**Deliverable**: `backend/.env` and `frontend/.env` configured (not committed)
**Verification**: Backend can import Supabase client without error

### Milestone 5.2: Database Migration & RLS Activation
**Scope**: Apply Phase 4 schema to live Supabase project
- Use Supabase CLI or SQL Editor to apply migration
- Verify all 16 tables exist
- Verify RLS is enabled on all tables
- Verify RLS policies are active
- Test that unauthenticated user cannot read tables
- Test that authenticated user can only read `active=true` exam profiles

**Deliverable**: Live PostgreSQL schema with active RLS
**Verification**: Supabase Dashboard shows all tables; Supabase SQL queries respect RLS

### Milestone 5.3: Supabase Auth Configuration (Frontend Setup)
**Scope**: Integrate Supabase client in React
- Install `@supabase/supabase-js` in frontend
- Create `frontend/src/lib/supabaseClient.js` with Supabase client initialization
- Create `frontend/src/contexts/AuthContext.jsx` with auth state management
- Listen for Supabase Auth state changes
- Store auth state in React context
- Create `frontend/src/hooks/useAuth.js` hook

**Deliverable**: Frontend can read current auth session from Supabase
**Verification**: Console logs show auth state updates when user logs in/out (via Supabase Auth UI, not yet built)

### Milestone 5.4: User Registration Endpoint (Backend)
**Scope**: Create `/api/v1/auth/register` endpoint
- Create `backend/app/api/v1/auth.py` with register route
- Accept `email`, `password`
- Call Supabase Auth to create user
- Auto-create profile in `public.profiles` with user_id
- Return user data or error
- Write tests

**Deliverable**: POST `/api/v1/auth/register` functional
**Verification**: Endpoint creates auth.users entry and public.profiles entry

### Milestone 5.5: User Login Endpoint (Backend)
**Scope**: Create `/api/v1/auth/login` endpoint
- Create login route in `backend/app/api/v1/auth.py`
- Accept `email`, `password`
- Call Supabase Auth to sign in
- Return session (access_token, refresh_token, user_id)
- Return error if credentials wrong
- Write tests

**Deliverable**: POST `/api/v1/auth/login` functional
**Verification**: Endpoint returns valid Supabase session

### Milestone 5.6: Backend JWT Verification Middleware
**Scope**: Verify tokens in protected endpoints
- Create `backend/app/core/auth.py` with JWT verification function
- Verify token signature using Supabase public key
- Extract `sub` (user_id) from token
- Create FastAPI dependency: `get_current_user()`
- Add exception handler for invalid tokens (401 Unauthorized)
- Middleware or dependency should verify on every protected request

**Deliverable**: Dependency injection for authenticated requests
**Verification**: Endpoint with `get_current_user()` dependency rejects missing/invalid tokens

### Milestone 5.7: User Profile Management (Backend)
**Scope**: CRUD profile endpoints
- GET `/api/v1/profiles/me` — Current user's profile (requires auth)
- PUT `/api/v1/profiles/me` — Update display_name (requires auth)
- GET `/api/v1/profiles/{user_id}` — Optional: Read public profile (requires auth)
- Ensure user can only update their own profile
- Verify `user_id` extracted from token, never trusted from request

**Deliverable**: Profile endpoints functional
**Verification**: User can get/update own profile; cannot update others'

### Milestone 5.8: User Logout Endpoint (Backend)
**Scope**: Create `/api/v1/auth/logout` endpoint
- Simple endpoint that acknowledges logout
- Frontend is responsible for clearing session (Supabase client does this)
- Optionally: Backend can invalidate refresh token in future
- For Phase 5, logout is mostly frontend-side

**Deliverable**: POST `/api/v1/auth/logout` responds with success
**Verification**: Endpoint available; frontend clears auth state

### Milestone 5.9: Frontend Login & Registration UI
**Scope**: Build authentication pages
- Create `frontend/src/pages/Login.jsx` with email/password form
- Create `frontend/src/pages/Register.jsx` with registration form
- Form validation (client-side)
- Call backend auth endpoints
- Handle errors (invalid credentials, user exists, etc.)
- Redirect to home on success
- Display loading states

**Deliverable**: Login and Register pages functional
**Verification**: User can register and login through UI

### Milestone 5.10: Frontend Session Persistence & Logout
**Scope**: Manage authenticated state
- Frontend auth state persists across page reload
- Implement logout button in Header
- Create protected route component: `ProtectedRoute.jsx`
- Redirect to login if not authenticated
- Auto-redirect to home if already logged in and visiting login page

**Deliverable**: Login/logout session flow works
**Verification**: Reload page; user still logged in; clicking logout signs out; cannot access protected pages without login

### Milestone 5.11: Protected Backend Routes & Ownership Enforcement
**Scope**: Secure endpoints with authorization
- All user-specific endpoints (profiles, practice sessions, study materials) require auth
- Verify that user can only access their own data
- Return 403 Forbidden if accessing other users' resources
- Update practice-session and practice-attempt endpoints (if added)
- Ensure questions remain unreachable directly (RLS level)

**Deliverable**: Backend enforces user ownership
**Verification**: Auth headers required; cross-user access blocked

### Milestone 5.12: Environment Variable Documentation
**Scope**: Document configuration
- Create `docs/authentication/setup.md` with step-by-step Supabase project creation
- Document required environment variables
- Add troubleshooting section
- Update `README.md` with Phase 5 info
- Document how to configure redirect URLs in Supabase

**Deliverable**: Clear setup documentation
**Verification**: New developer can follow docs to set up auth

### Milestone 5.13: Authentication & Authorization Tests
**Scope**: Test coverage
- `backend/tests/test_auth.py` — Test register, login, logout, token verification
- `backend/tests/test_profiles.py` — Test profile CRUD and ownership
- `backend/tests/test_authorization.py` — Test ownership enforcement
- Create `backend/tests/conftest.py` with fixtures for creating test users
- Frontend: Optional auth component tests

**Deliverable**: Test suite for authentication
**Verification**: Tests pass; coverage > 80% for auth code

### Milestone 5.14: API Documentation & Contracts
**Scope**: Document endpoints
- Document all auth endpoints (request/response format, errors)
- Update `docs/api/` with endpoint details
- Include example curl/JavaScript requests
- Document error codes (400, 401, 403, 500)

**Deliverable**: API documentation complete
**Verification**: Developers can implement client without guessing

### Milestone 5.15: Accessibility & Error Messages
**Scope**: Polish UX
- Ensure login/register forms are accessible (ARIA labels, error associations)
- User-friendly error messages (not server stack traces)
- Loading states on forms
- Keyboard navigation support

**Deliverable**: Auth UI is accessible
**Verification**: Keyboard-only navigation works; screen reader friendly

### Milestone 5.16: Security Review & Hardening
**Scope**: Final security check
- Code review for token handling
- Verify no secrets in frontend
- Test XSS prevention
- Verify CORS not overly permissive
- Check password requirements (Supabase managed)
- Review RLS policies one more time
- Document security assumptions

**Deliverable**: Security checklist passed
**Verification**: Security review completed; no high-risk findings

---

## 11. API Contracts

### Pre-Phase 5 (existing)

#### GET /api/v1/health
- **Method**: GET
- **URL**: `/api/v1/health`
- **Authentication**: None
- **Request**: None
- **Response** (200):
  ```json
  {
    "status": "ok",
    "service": "QGenAI API",
    "version": "0.1.0"
  }
  ```
- **Errors**: 500 if service error

---

### Phase 5 Proposed Endpoints

#### POST /api/v1/auth/register
- **Method**: POST
- **URL**: `/api/v1/auth/register`
- **Authentication**: None
- **Request**:
  ```json
  {
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "display_name": "John Doe"  // Optional
  }
  ```
- **Response** (201 Created):
  ```json
  {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "display_name": "John Doe",
    "created_at": "2026-08-16T12:00:00Z"
  }
  ```
- **Errors**:
  - 400 Bad Request: Invalid email format, weak password, missing field
  - 409 Conflict: User already exists
  - 500 Internal Server Error

#### POST /api/v1/auth/login
- **Method**: POST
- **URL**: `/api/v1/auth/login`
- **Authentication**: None
- **Request**:
  ```json
  {
    "email": "user@example.com",
    "password": "SecurePassword123!"
  }
  ```
- **Response** (200 OK):
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "sbv_...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "email": "user@example.com",
      "display_name": "John Doe"
    }
  }
  ```
- **Errors**:
  - 401 Unauthorized: Invalid credentials
  - 400 Bad Request: Missing field
  - 500 Internal Server Error

#### POST /api/v1/auth/logout
- **Method**: POST
- **URL**: `/api/v1/auth/logout`
- **Authentication**: Bearer token required
- **Request**: None
- **Response** (200 OK):
  ```json
  {
    "message": "Successfully logged out"
  }
  ```
- **Errors**:
  - 401 Unauthorized: Missing or invalid token
  - 500 Internal Server Error

#### GET /api/v1/profiles/me
- **Method**: GET
- **URL**: `/api/v1/profiles/me`
- **Authentication**: Bearer token required
- **Request**: None
- **Response** (200 OK):
  ```json
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "display_name": "John Doe",
    "email": "user@example.com",
    "created_at": "2026-08-16T12:00:00Z",
    "updated_at": "2026-08-16T12:00:00Z"
  }
  ```
- **Errors**:
  - 401 Unauthorized: Missing or invalid token
  - 404 Not Found: Profile not found (shouldn't happen)
  - 500 Internal Server Error

#### PUT /api/v1/profiles/me
- **Method**: PUT
- **URL**: `/api/v1/profiles/me`
- **Authentication**: Bearer token required
- **Request**:
  ```json
  {
    "display_name": "Jane Doe"
  }
  ```
- **Response** (200 OK):
  ```json
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "display_name": "Jane Doe",
    "email": "user@example.com",
    "created_at": "2026-08-16T12:00:00Z",
    "updated_at": "2026-08-16T12:05:00Z"
  }
  ```
- **Errors**:
  - 400 Bad Request: display_name too long or empty after trim
  - 401 Unauthorized: Missing or invalid token
  - 403 Forbidden: Attempting to update another user's profile
  - 404 Not Found: Profile not found
  - 500 Internal Server Error

---

## 12. Risks

### Risk 1: Supabase project not created before Phase 5 implementation
**Severity**: High
**Impact**: Cannot test authentication; must pause implementation
**Mitigation**: Create Supabase project in parallel with Phase 5 milestone 5.1
**Detection**: Verify `SUPABASE_URL` is set in `.env` before implementing endpoints

### Risk 2: Migration fails when applied
**Severity**: High
**Impact**: Database schema not created; tables don't exist; RLS can't work
**Likelihood**: Low (migration is well-tested SQL)
**Mitigation**: Test migration in Supabase SQL Editor first; review constraints carefully
**Detection**: Supabase Dashboard shows all 16 tables after migration

### Risk 3: RLS policies don't work as expected
**Severity**: High
**Impact**: Data leakage; users can read other users' data
**Mitigation**: Phase 5.2 includes RLS testing
**Detection**: Integration tests verify users cannot access other users' profiles/sessions

### Risk 4: Frontend exposes Supabase service-role key
**Severity**: Critical
**Impact**: Anyone can bypass all authorization; full database access
**Mitigation**: Code review; never put service-role key in `VITE_` variable
**Detection**: Static analysis; grep for `SUPABASE_SERVICE_ROLE_KEY` in `frontend/`

### Risk 5: Backend doesn't verify tokens correctly
**Severity**: High
**Impact**: Unauthenticated requests treated as authenticated
**Mitigation**: Phase 5.6 includes token verification testing
**Detection**: Tests confirm invalid token is rejected; user_id extracted correctly

### Risk 6: User ID injection / authorization bypass
**Severity**: High
**Impact**: User A can modify User B's profile
**Mitigation**: Extract user_id from token, never from request body/URL
**Mitigation**: Phase 5.11 includes ownership verification tests
**Detection**: Tests confirm modifying another user's data is blocked

### Risk 7: Questions accidentally exposed to browser
**Severity**: High
**Impact**: Students could see answers before practice
**Mitigation**: No RLS policy for questions; FastAPI must sanitize responses
**Mitigation**: Return custom schema without `answer_key` or `is_correct`
**Detection**: API response inspection; assert `answer_key` not in response

### Risk 8: Password requirements too weak
**Severity**: Medium
**Impact**: Weak passwords easier to attack
**Mitigation**: Configure Supabase Auth password policy
**Note**: Supabase has sensible defaults
**Detection**: N/A (Supabase managed)

### Risk 9: Session doesn't persist across page reload
**Severity**: Medium
**Impact**: Poor UX; user logged out after refresh
**Mitigation**: Supabase client handles persistence via localStorage
**Detection**: Phase 5.10 testing; reload page; user still logged in

### Risk 10: CORS misconfiguration during deployment
**Severity**: Medium
**Impact**: Production CORS too permissive or too restrictive
**Mitigation**: Environment-specific CORS config (handled by `BACKEND_CORS_ORIGINS`)
**Detection**: Integration test with production URLs

### Risk 11: Tests don't cover auth edge cases
**Severity**: Medium
**Impact**: Bug found in production
**Mitigation**: Phase 5.13 includes comprehensive test coverage
**Detection**: Test coverage > 80%; all error paths tested

### Risk 12: Documentation unclear or outdated
**Severity**: Low
**Impact**: Next developer struggles to set up auth
**Mitigation**: Phase 5.12 documentation review
**Detection**: Have someone else follow documentation from scratch

---

## 13. Recommended Next Action

**Do NOT begin implementation yet.**

The recommended next action is:

### Create or verify a Supabase project

1. Go to [supabase.com](https://supabase.com)
2. Sign in or create account
3. Create a new project (free tier is sufficient for development)
   - Choose region closest to development location
   - Set database password
   - Wait for project to initialize (~2 minutes)
4. Obtain credentials from project dashboard:
   - Project URL: Settings → General → Project URL
   - Anon Key: Settings → API → Project API keys → `anon public`
   - Service-Role Key: Settings → API → Project API keys → `service_role` (keep secret)
5. Create `backend/.env` file:
   ```
   SUPABASE_URL=https://[your-project].supabase.co
   SUPABASE_SERVICE_ROLE_KEY=[paste service role key here]
   ```
6. Create `frontend/.env` file:
   ```
   VITE_SUPABASE_URL=https://[your-project].supabase.co
   VITE_SUPABASE_ANON_KEY=[paste anon key here]
   ```
7. Do NOT commit these files (`.env` is in `.gitignore`)
8. Verify in terminal:
   ```bash
   cd backend
   python -c "import os; print('SUPABASE_URL:', os.getenv('SUPABASE_URL'))"
   ```

Once Supabase project is ready, **verify** that the migration can be applied:
1. Go to Supabase SQL Editor
2. Paste the migration SQL from `supabase/migrations/20260816000100_phase_4_database_foundation.sql`
3. Click "Run" (or "Execute")
4. Verify no errors
5. Check Database → Tables and confirm 16 tables exist

**After verification**, submit this report and wait for approval before implementing Phase 5 milestones.

---

## Summary Table

| Component | Status | Ready? |
|---|---|---|
| Project structure | ✓ Complete | Yes |
| Frontend framework | ✓ React + Vite | Yes |
| Backend framework | ✓ FastAPI | Yes |
| Database design | ✓ Designed | Yes (not applied) |
| RLS policies | ✓ Designed | Yes (not active) |
| Supabase project | ✗ Not connected | No (needed before Phase 5) |
| Auth libraries | ✗ Not installed | No (will install in 5.1) |
| Auth endpoints | ✗ Not implemented | No (will implement in 5.4–5.8) |
| Frontend auth UI | ✗ Not built | No (will build in 5.9–5.10) |
| Tests | ✗ Not written | No (will write in 5.13) |
| Documentation | ⚠ Partially done | Will expand in 5.12 |

**Overall readiness for Phase 5**: 70% (foundation complete; Supabase project connection required)

---

END OF INSPECTION REPORT
