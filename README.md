# CKB Tracker

Martial arts school attendance tracking, student progress monitoring, and gym management system.

**Live:** Frontend → [ckb-tracker.vercel.app](https://ckb-tracker.vercel.app) | Backend → [ckb-tracker-api-dev.onrender.com](https://ckb-tracker-api-dev.onrender.com)

## Current Status

CKB Tracker is a responsive web application with an installable PWA and thin Capacitor Android/iOS wrappers. Normal users open in the Student Portal, while the root route remains the staff-authenticated kiosk. Authenticated data is online-only; native store signing, broader device testing, and notifications remain planned work. See `MOBILE_APP_PLAN.md` and `MOBILE_APP_READINESS_CHECKLIST.md` for the mobile roadmap.

The repository currently has one Render-backed application environment represented by `ckb-tracker-api-dev.onrender.com`; a separate production Render service/database is not defined in `backend/render.yaml`. Because there is no separate staging environment, deployments must be treated as production changes even though the application currently has no active users.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS v4 |
| Backend | Python 3.12+, FastAPI, SQLAlchemy, Pydantic v2 |
| Database | SQLite (dev) / PostgreSQL (production, Render managed) |
| Auth | JWT (access + refresh tokens), CSRF double-submit cookie, bcrypt |
| Testing | pytest + pytest-cov (backend), Vitest (frontend unit), Playwright (E2E) |
| CI/CD | GitHub Actions → test on push/PR; manual deploy workflow to Vercel + Render |
| Infrastructure | Vercel (frontend), Render (backend + PostgreSQL + persistent disk for photos) |

---

## Architecture

```mermaid
graph TB
    Browser["Browser / Kiosk UI"] --> Vercel["Vercel (Next.js 16)"]
    Vercel --> Render["Render (FastAPI + Uvicorn)"]
    Render --> PG["Render PostgreSQL"]

    subgraph "Frontend (ckb-tracker/)"
        Vercel
    end

    subgraph "Backend (backend/)"
        Render --> Routers["Routers<br/>auth / users / classes<br/>kiosk / attendance<br/>feedback / comments<br/>dashboard / admin"]
        Routers --> Models["SQLAlchemy Models"]
        Models --> PG
    end

    subgraph "CI/CD (GitHub Actions)"
        GH["Push / PR"] --> Test["pytest + vitest<br/>+ lint / migration checks"]
        Dispatch["Manual workflow_dispatch"] --> Deploy["Deploy selected environment"]
        Test --> Deploy
    end
```

---

## Data Model

### Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : assigns
    USERS ||--o{ ATTENDANCE : attends
    USERS ||--o{ CLASS_FEEDBACK : gives
    USERS ||--o{ COMMENTS : authors
    USERS ||--o{ COMMENTS : "targeted by"
    USERS ||--o{ SESSION_TOKENS : "owns tokens"
    GYM_LOCATIONS ||--o{ CLASS_SCHEDULE : hosts
    CLASS_TYPES ||--o{ CLASS_SCHEDULE : categorizes
    CLASS_SCHEDULE ||--o{ ATTENDANCE : tracks
    CLASS_SCHEDULE ||--o{ CLASS_INSTANCES : "has instances"
    CLASS_SCHEDULE ||--o| CURRICULUM : "has curriculum"
    CURRICULUM ||--o{ LESSONS : contains
    CLASS_INSTANCES ||--o{ ATTENDANCE : records
    CLASS_INSTANCES ||--o{ CLASS_FEEDBACK : receives
    TERMS ||--o{ TERM_TARGETS : defines
    ATTENDANCE ||--o| CLASS_FEEDBACK : "optional feedback"
    COMMENTS ||--o{ COMMENTS : "self-referential (replies)"

    USERS {
        int id PK
        string user_uuid UK
        string first_name
        string last_name
        string email UK
        string password_hash "bcrypt"
        string pin_hash "bcrypt, nullable"
        string rank "default: White"
        date last_graded_date
        text comments
        string nicknames
        string profile_image_url
        float image_offset_x
        float image_offset_y
        bool is_current
        datetime effective_date
        datetime end_date
        datetime created_date
        datetime updated_date
    }

    ROLES {
        int id PK
        string name UK "Student|Teacher|Admin|Tablet|Kiosk"
        text description
    }

    USER_ROLES {
        int id PK
        string user_uuid FK
        int role_id FK
        bool is_current
        datetime effective_date
        datetime end_date
        datetime created_date
        datetime updated_date
    }

    GYM_LOCATIONS {
        int id PK
        string name UK
        text address
    }

    CLASS_TYPES {
        int id PK
        string name UK "Gi|No-Gi|MMA|Open Mat|Kids"
    }

    CLASS_SCHEDULE {
        int id PK
        string class_uuid UK
        string class_name
        string day "Monday-Sunday"
        string time "HH:MM"
        text description
        float points
        int gym_id FK
        int class_type_id FK
        bool is_current
        datetime effective_date
        datetime end_date
        datetime created_date
    }

    CLASS_INSTANCES {
        int id PK
        int class_id FK
        date class_date
        string teacher_uuid FK
        int lesson_id FK
        datetime created_at
        datetime updated_at
    }

    ATTENDANCE {
        int id PK
        string user_uuid FK
        int class_id FK
        int class_instance_id FK
        string teacher_uuid FK
        int user_role_id FK
        date attendance_date
        string status "pending|confirmed|cancelled"
        string confirmed_by FK
        datetime confirmed_at
        datetime created_at
    }

    CLASS_FEEDBACK {
        int id PK
        string user_uuid FK
        int attendance_id FK
        int class_instance_id FK
        string rating "thumbs_up|thumbs_down"
        text comment
        datetime created_at
        datetime updated_at
    }

    COMMENTS {
        int id PK
        string comment_uuid UK
        int parent_comment_id FK "self-ref"
        string author_uuid FK
        string target_user_uuid FK
        text content
        string rating "positive|negative"
        datetime created_at
        datetime updated_at
    }

    TERMS {
        int id PK
        string term_name UK
        date start_date
        date end_date
        datetime created_at
    }

    TERM_TARGETS {
        int id PK
        int term_id FK
        string rank
        float target "attendance points goal"
    }

    CURRICULUM {
        int id PK
        int class_id FK UK
        string name
        text description
        datetime created_at
        datetime updated_at
    }

    LESSONS {
        int id PK
        int curriculum_id FK
        string title
        text description
        string lesson_plan_url
        string video_folder_url
        datetime created_at
        datetime updated_at
    }

    SESSION_TOKENS {
        int id PK
        string token_jti UK
        string user_uuid FK
        string token_type "access|refresh"
        datetime expires_at
        datetime created_at
    }

    AUDIT_LOGS {
        int id PK
        datetime timestamp
        string actor_uuid
        string action
        string resource_type
        string resource_uuid
        text detail
        string ip_address
        string user_agent
        bool success
    }

    WEBSITE_THEMES {
        int id PK
        string name UK
        bool is_active
        text config JSON
        datetime created_at
        datetime updated_at
    }

    NEWS {
        int id PK
        string title
        text content
        bool is_published
        datetime created_at
        datetime updated_at
    }

    KIOSK_AUTH {
        int id PK
        string pin_hash "legacy kiosk PIN"
        datetime created_at
        datetime updated_at
    }
```

### Table Relationships Summary

The ORM currently defines 23 model classes. In addition to the core attendance entities shown below, the current schema includes `rank_tiers`, `points_adjustments`, `invite_tokens`, and `reset_tokens`; these support belt-degree display, audited point changes, and email onboarding/recovery.

```
users ──┬── user_roles ── roles          (many-to-many via user_roles)
        ├── attendance                    (student check-ins)
        ├── class_feedback               (student feedback on classes)
        ├── comments (as author)         (coach feedback on students)
        ├── comments (as target_user)    (student receiving feedback)
        ├── class_instances (as teacher) (which teacher taught)
        └── session_tokens              (JWT tracking/revocation)

class_schedule ──┬── gym_locations       (which gym)
                 ├── class_types         (Gi, No-Gi, etc.)
                 ├── attendance          (per-session records)
                 ├── class_instances     (occurrences on specific dates)
                 └── curriculum ── lessons (lesson plans)

terms ── term_targets                    (points needed per rank per term)
```

---

## API Endpoints

### Auth (`/auth`)

| Method | Path | Auth | Rate Limit | Description |
|--------|------|------|------------|-------------|
| POST | `/auth/login` | — | 5/min | Email/password login, returns JWT cookies |
| POST | `/auth/teacher-login` | — | 5/min | Teacher/admin-only login |
| POST | `/auth/refresh` | Cookie | 10/min | Rotate refresh token, get new access token |
| POST | `/auth/logout` | Cookie | 60/min | Revoke current tokens, clear cookies |
| POST | `/auth/logout-all` | Cookie | 60/min | Revoke all user sessions |
| GET | `/auth/me` | JWT | 60/min | Current user info + roles |
| GET | `/auth/csrf-token` | — | 60/min | Get CSRF token |
| GET | `/auth/check-password/{uuid}` | JWT | 60/min | Check if user has password set |
| POST | `/auth/send-invite` | Lite-Admin | 60/min | Send invite email to new/existing user |
| POST | `/auth/resend-invite` | Lite-Admin | 60/min | Resend invite with new token |
| GET | `/auth/invite?token=` | — | 60/min | Validate invite token |
| POST | `/auth/accept-invite` | — | 5/min | Accept invite, set password + PIN, auto-login |
| POST | `/auth/forgot-password` | — | 5/min | Send password reset email |
| POST | `/auth/reset-password` | — | 5/min | Reset password via token |
| POST | `/auth/forgot-pin` | — | 5/min | Send PIN reset email |
| POST | `/auth/reset-pin` | — | 5/min | Reset PIN via token |

### Kiosk (`/kiosk`)

| Method | Path | Auth | Rate Limit | Description |
|--------|------|------|------------|-------------|
| POST | `/kiosk/unlock` | — | 5/min | Staff email/password → unlocks kiosk |
| POST | `/kiosk/lock` | JWT | 5/min | Revoke kiosk session, lock kiosk |
| POST | `/kiosk/verify-user-pin` | JWT | 10/min | Find user by PIN (all users) |
| POST | `/kiosk/verify-pin-for-user` | JWT | 10/min | Verify specific user's PIN |
| POST | `/kiosk/verify-pin` | JWT | 10/min | Legacy kiosk PIN verification |
| PUT | `/kiosk/update-pin` | JWT | 10/min | Update kiosk PIN |
| POST | `/kiosk/setup` | JWT | 3/min | Initialize/change kiosk PIN |

Kiosk staff access uses a bearer access token held in JavaScript memory. The current configured idle timeout is 240 minutes through `KIOSK_IDLE_MINUTES`; access tokens are refreshed automatically where possible, and refresh failure locks the kiosk.

### Users (`/users`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/users` | Admin | List all users (paginated, filterable) |
| GET | `/users/{uuid}` | JWT | Get user details |
| POST | `/users` | Admin | Create user |
| PUT | `/users/{uuid}` | Admin | Update user |
| DELETE | `/users/{uuid}` | Admin | Soft-delete user |
| POST | `/users/{uuid}/photo` | Admin | Upload profile photo (saved to Render persistent disk) |
| DELETE | `/users/{uuid}/photo` | Admin | Delete profile photo |
| PUT | `/users/{uuid}/photo-position` | Admin | Update photo crop position (offsetX, offsetY) |

### Classes (`/classes`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/classes` | — | List active class schedules |
| POST | `/classes` | Admin | Create class schedule |
| PUT | `/classes/{id}` | Admin | Update class |
| DELETE | `/classes/{id}` | Admin | Soft-delete class |

### Attendance (`/attendance`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/attendance/user/{uuid}` | JWT | User's attendance records |
| GET | `/attendance/date` | JWT | Attendance by date |
| POST | `/attendance/check-in` | JWT | Single class check-in |
| POST | `/attendance/bulk-check-in` | JWT | Bulk check-in (multiple classes) |
| POST | `/attendance/confirm` | Teacher | Confirm pending attendance |
| POST | `/attendance/cancel` | Teacher | Cancel attendance |
| GET | `/attendance/pending` | Teacher | List pending attendance |
| GET | `/attendance/stats/{uuid}` | JWT | User attendance statistics |

### Dashboard (`/dashboard`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/dashboard/{uuid}` | JWT | Class count, points, trend data |
| GET | `/dashboard/{uuid}/attendance-trend` | JWT | Monthly attendance breakdown |

### Comments (`/comments`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/comments/user/{uuid}` | JWT | Comments about a user |
| POST | `/comments` | Teacher | Create comment |
| PUT | `/comments/{id}` | Teacher | Update comment |
| DELETE | `/comments/{id}` | Teacher | Delete comment |

### Other Endpoints

| Path | Auth | Description |
|------|------|-------------|
| `/gym-locations` | Admin | CRUD gym locations |
| `/class-types` | Admin | CRUD class types |
| `/class-instances` | JWT | CRUD class instances (specific dates) |
| `/curricula` | Admin | CRUD curricula linked to classes |
| `/lessons` | Admin | CRUD lessons within curricula |
| `/terms` | Admin | CRUD academic terms |
| `/feedback` | JWT | CRUD class feedback |
| `/roles` | Admin | List roles |
| `/news` | — | Published news (GET) / Admin CRUD |
| `/themes` | Admin | Website theme management |
| `/database` | Admin | DB stats endpoint |
| `/audit` | Admin | Paginated audit log viewer |
| `/rank-tiers` | Admin | Rank and degree configuration |
| `/points-adjustments` | Admin | Attendance points adjustments |
| `/admin/*` | Admin/Lite-Admin | Invites, resets, activation, and administrative operations |

Admin invite API requests exposed through the production Vercel proxy are `GET /admin/invites`, `DELETE /admin/invites/{invite_id}`, and `POST /admin/test-email`. The frontend `/admin` page itself is not proxied; only these API requests are forwarded to Render.

---

## Frontend Routes

| Route | Access | Description |
|-------|--------|-------------|
| `/` | Public | Kiosk landing page (locked/unlocked) |
| `/login` | Public | Staff login (admin/teacher dashboard) |
| `/accept-invite` | Public | Invite acceptance — set password + PIN |
| `/forgot-password` | Public | Request password reset email |
| `/reset-password` | Public | Reset password via email link |
| `/forgot-pin` | Public | Request PIN reset email |
| `/reset-pin` | Public | Reset PIN via email link |
| `/kiosk/select` | Kiosk | Student class selection |
| `/kiosk/confirm` | Kiosk | PIN re-entry + confirmation |
| `/check-in` | JWT | Tablet check-in flow |
| `/portal` | JWT | Student portal (attendance, progress) |
| `/teacher` | Teacher | Teacher dashboard, including searchable manual student attendance entry |
| `/admin` | Admin | Admin dashboard (users, classes, data) with searchable student selectors |
| `/(protected)` | JWT | Various protected routes |

### Student Selection Behavior

Student selectors use a shared searchable combobox. Results are ordered by first name, then last name, and can be narrowed by typing a student's name, email address, or rank. This behavior is available in the Teacher Dashboard manual attendance entry, Admin Performance Analytics, and teacher comment creation. The Admin User Admin member list keeps its existing name/email/rank search while ordering members by first name, then last name.

### Kiosk Security Model

The kiosk at `/` has two states:

- **LOCKED** (default): Branding + "Staff Sign In" button + news feed. No API calls to protected endpoints.
- **UNLOCKED**: Staff authenticated via `/kiosk/unlock`. Students can search → enter PIN → select classes → check in.

Key rules:
- Staff JWT stored in JavaScript memory (module variable), never localStorage/cookies
- Configurable idle timer; current Render value is 240 minutes → auto-lock + discard token
- PIN endpoints protected by `Authorization: Bearer <staff_token>`
- PIN lockout: 3 failed attempts → 5-minute cooldown (429 + Retry-After)

Normal staff authentication uses HTTP-only cookies with CSRF protection. The CSRF token is held in `sessionStorage`; bearer access tokens are used only for the kiosk flow and are held in memory. The primary authentication implementation is FastAPI/JWT; Supabase dependencies remain in the frontend but Supabase is not the production authentication provider.

---

## Getting Started

### Prerequisites

- Node.js 20+ (frontend)
- Python 3.12+ with [uv](https://docs.astral.sh/uv/) (backend)

### Backend Setup

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
# → http://localhost:8000
```

Startup applies migrations through the Render start command and safely initializes rank tiers/backfills rank-tier links. It does not automatically seed the full demo dataset. Use the explicit bootstrap tooling when setting up a local or test database.

### Frontend Setup

```bash
cd ckb-tracker
npm install
npm run dev
# → http://localhost:3000
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `.env.local` (defaults to Render production URL otherwise).

For Vercel deployments, set `NEXT_PUBLIC_API_PROXY=true` so browser requests use same-origin paths. The Vercel rewrite forwards API requests to Render while leaving frontend routes such as `/admin`, `/kiosk/select`, and `/kiosk/confirm` on Next.js.

### Running Tests

```bash
# Backend (pytest + coverage)
cd backend
uv run pytest tests/ --cov=app --cov-report=term-missing

# Frontend unit (Vitest)
cd ckb-tracker
npm run test

# Frontend E2E (Playwright — requires backend + frontend running)
cd ckb-tracker
npx playwright test
```

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, middleware, lifespan
│   │   ├── database.py          # SQLAlchemy engine + session
│   │   ├── models.py            # 18 ORM models
│   │   ├── schemas.py           # Pydantic v2 request/response schemas
│   │   ├── auth/
│   │   │   ├── config.py        # Token durations, cookie settings
│   │   │   ├── csrf.py          # CSRF token generation + validation
│   │   │   ├── jwt_utils.py     # JWT create/decode/revoke
│   │   │   └── limiter.py       # Rate limit tiers (slowapi)
│   │   ├── routers/             # 20 route modules
│   │   ├── services/
│   │   │   ├── audit.py         # Structured audit logging
│   │   │   └── email.py         # SMTP invite & password/PIN reset emails
│   │   └── __init__.py
│   ├── tests/                   # pytest suite (run with pytest/coverage commands)
│   ├── scripts/
│   │   └── generate_secrets.py  # Secure key generation
│   ├── seed_complete_data.py    # Full demo data seeder
│   ├── render.yaml              # Render Blueprint (web + DB)
│   └── pyproject.toml
│
├── ckb-tracker/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx         # Kiosk landing (locked/unlocked)
│   │   │   ├── layout.tsx       # Root layout + providers
│   │   │   ├── kiosk/           # Kiosk context + UI components
│   │   │   ├── login/           # Staff login page
│   │   │   ├── accept-invite/   # Invite acceptance (password + PIN)
│   │   │   ├── forgot-password/ # Request password reset
│   │   │   ├── reset-password/  # Reset password via token
│   │   │   ├── forgot-pin/      # Request PIN reset
│   │   │   ├── reset-pin/       # Reset PIN via token
│   │   │   ├── check-in/        # Tablet check-in page
│   │   │   ├── portal/          # Student portal
│   │   │   ├── teacher/         # Teacher dashboard
│   │   │   └── admin/           # Admin dashboard
│   │   ├── components/          # Shared UI components
│   │   ├── lib/
│   │   │   ├── api.ts           # Axios client + all API methods
│   │   │   ├── supabase.ts      # Supabase client config
│   │   │   └── utils.ts         # Utility functions
│   │   ├── types/
│   │   │   └── index.ts         # Shared TypeScript types
│   │   └── __tests__/           # Vitest test files
│   ├── e2e/                     # Playwright E2E tests
│   ├── vercel.json
│   └── package.json
│
├── .github/workflows/
│   ├── test.yml                 # CI (every push/PR)
│   └── deploy.yml               # Manual environment-selected deployment
│
├── deployment_phases.md         # Current deployment reference
├── progress.md                  # Full project changelog
└── AGENTS.md                    # AI agent guidelines
```

---

### Check-In Flow by User Type

| Who | PIN Required? | Notes |
|-----|---------------|-------|
| Student (kiosk) | ✅ Yes | Self-service kiosk flow |
| Tablet user | ✅ Yes | Operator checks in students |
| Teacher | ❌ No | Direct bypass |
| Admin | ❌ No | Direct bypass |

---

## Email-Based Onboarding Flow

New students receive an invite email with a tokenized link to `/accept-invite?token=...`. The flow:
1. **Admin** sends invite via `/auth/send-invite` (email + optional name)
2. If email doesn't exist, a new user is auto-created; if it exists but has no password, the invite is sent
3. **User** clicks link → invite token validated against server-side hash (SHA-256)
4. **User** sets password (8+ chars, complexity rules) and kiosk PIN (4-8 digits)
5. **Server** hashes both with bcrypt, marks invite consumed, auto-logs in user
6. Token expires after 7 days; admin can resend via `/auth/resend-invite`. Failed SMTP delivery still creates the invite record and returns a delivery-failure message, so SMTP must be configured in the backend environment.

Forgot password/PIN flows follow the same tokenized email pattern (1-hour expiry).

**Timezone note:** Database timestamps are stored as naive UTC for SQLite/PostgreSQL compatibility. The frontend treats existing naive API timestamps as UTC when displaying them. Attendance dates use the timezone resolution order `SITE_TIMEZONE` → validated browser timezone (`X-Client-Timezone`) → UTC. The `tzdata` package provides IANA timezone and daylight-saving rules; do not add a manual DST offset or toggle. The future Admin Site Settings tab will make the database-configured site timezone authoritative.

For frontend deployments, `NEXT_PUBLIC_SITE_TIMEZONE` may be set to the same IANA timezone as `SITE_TIMEZONE`. If it is absent, the browser timezone is used for display. The current fallback is intentionally configurable and is not hardcoded to New Zealand.

## Security Features

- **JWT with rotation**: Short-lived access tokens (10 min), refresh token rotation with revocation
- **CSRF protection**: Double-submit cookie pattern, constant-time comparison, Bearer token exemption
- **Rate limiting**: 12 tiers across all endpoints (auth: 5/min, PIN: 10/min, general: 60/min)
- **PIN lockout**: 3 failed attempts → 5-minute cooldown with `Retry-After` header
- **Password policy**: 8+ chars, uppercase, lowercase, digit, special character required
- **Audit logging**: 15+ event types tracked with actor, IP, user-agent, success/failure
- **Security headers**: HSTS, CSP (allows cross-origin images from API), X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy
- **Request size limits**: 1 MB JSON, 10 MB multipart
- **Global exception handler**: No stack trace leakage in production
- **Server-side session management**: JTI blacklisting, 24-hour absolute session cap
- **Kiosk token**: In-memory only (no localStorage), auto-cleared after the configured idle timeout (currently 240 minutes)

---

## Deployment

Deployment uses GitHub Actions:

1. Push/PR to any branch → runs `test.yml` (lint, tests, migrations, coverage artifacts, and non-blocking E2E).
2. A maintainer manually migrates the live Render database when a release includes a pending schema migration. Follow the complete Phase 6C Render Shell procedure in `deployment_phases.md`.
3. A maintainer manually starts `deploy.yml` with `workflow_dispatch` and selects `dev` or `production`.
4. Deployment runs the required checks, then triggers the corresponding Render deploy hook and Vercel deployment.

| Environment | Frontend | Backend | Database |
|-------------|----------|---------|----------|
| Development | `localhost:3000` | `localhost:8000` | SQLite |
| Current live environment | `ckb-tracker.vercel.app` | `ckb-tracker-api-dev.onrender.com` | Render PostgreSQL |

---

## Database Bootstrap and Test Data

The Render start command runs `alembic upgrade head`. A fresh database requires the explicit CLI bootstrap command below to create roles and the initial admin/kiosk accounts. The current CLI does not automatically create the full demo dataset on application startup.

### CSV User Import

Import custom users by CSV via the existing endpoint:

```bash
curl -X POST https://ckb-tracker-api-dev.onrender.com/users/import-csv \
  -H "Authorization: Bearer <admin_token>" \
  -F "file=@users.csv"
```

CSV columns: `first_name, last_name, email, rank, nicknames, comments`
Max 500 rows per import.

### Object Creation Hierarchy

When setting up a new gym, create objects in this order due to database dependencies:

#### Tier 0 — No dependencies (create first)
1. **Gym Location** — physical gym name/address
2. **Class Types** — e.g. "Kids BJJ", "Adult BJJ", "Muay Thai"
3. **Rank Tiers** — belt ranks (White, Blue, Purple, Brown, Black + degrees)
4. **Terms** — term name + start/end dates

#### Tier 1 — Depends on Tier 0
5. **Users** (via invite) — optionally linked to a Rank Tier
6. **Term Targets** — linked to a Term

#### Tier 2 — Depends on Tier 0–1
7. **Class Schedules** — linked to Gym Location + Class Type (both optional but recommended)
8. **Curriculum** — linked to a Class Schedule

#### Tier 3 — Depends on Tier 2
9. **Lessons** — linked to a Curriculum
10. **Class Instances** — linked to a Class Schedule (teacher + lesson optional)

#### Tier 4 — Depends on Tier 3
11. **Attendance** — linked to a User + Class Schedule
12. **Class Feedback** — linked to Attendance + Class Instance + User

#### Visual Flow
```
Gym Location  ─┐
               ├─> Class Schedule ─> Curriculum ─> Lesson
Class Type   ─┘         │
                        └────────────────────────> Class Instance ─> Attendance ─> Feedback
Term ─> Term Targets
Rank Tiers ─> Users ─> (all of the above)
```

### Reset the Database

Via the Admin UI: **Admin → Database → Reset** (drops all tables and rebuilds from models).

Or via CLI: `uv run ckb migrate-and-bootstrap --email admin@example.com --password YourPassword`

### Bootstrap an Admin (after fresh deploy)

```
cd backend
uv run ckb bootstrap --email admin@example.com --password SecurePass123 --first-name Admin --last-name User
```

### Manual Render Migration Reference

For a live schema migration, do not run commands from a local machine against the production database and do not use the Admin UI reset action. Open the Render Shell for `ckb-tracker-api-dev`, run the documented backup, `alembic current`, `alembic upgrade head`, revision/table verification, restart, and smoke-test steps in `deployment_phases.md`, and record the resulting migration revision.

---

## License

Internal project — City Kickboxing BJJitsu.
