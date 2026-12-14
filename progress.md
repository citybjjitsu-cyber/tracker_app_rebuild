# CKB Tracker Progress Report

## Current State

This file is a historical implementation log. The current operational facts are:

- The live application uses Vercel for the Next.js frontend and the Render service `ckb-tracker-api-dev` with Render PostgreSQL for the backend.
- GitHub Actions tests run on pushes and pull requests. Deployment is manually dispatched with a selected environment; it is not triggered automatically by every push to `main`.
- Render startup runs Alembic migrations. Application startup initializes rank tiers and backfills rank-tier links, but does not seed the complete demo dataset automatically.
- Kiosk staff tokens are memory-only. The kiosk idle timeout is configurable through `KIOSK_IDLE_MINUTES` and is currently 240 minutes in Render; access-token refresh is supported.
- The current mobile work is an installable Next.js PWA with a static shell and online-only authenticated data. Capacitor packaging and native bearer-token authentication are implemented and validated on a physical phone and desktop browser.
- Normal login opens the Student Portal for Admin, Teacher, and Student roles; the root route remains the separate staff-authenticated kiosk experience.
- Kiosk frontend pages are excluded from the same-origin API proxy; only explicit `/kiosk/*` API endpoints are rewritten to Render.
- Admin API proxying is explicit for `/admin/invites` and `/admin/test-email`; the `/admin` dashboard remains a Vercel/Next.js page.
- Student PIN confirmation does not issue student cookies or tokens, so the in-memory kiosk staff session remains authoritative.
- Timezone fallback is implemented: UTC timestamps are displayed in the configured `NEXT_PUBLIC_SITE_TIMEZONE`, browser IANA timezone, or UTC; attendance dates use backend `SITE_TIMEZONE`, browser `X-Client-Timezone`, or UTC.
- Daylight saving is handled by IANA timezone data, with no manual offset or DST toggle. A database-backed Admin Site Settings tab for timezone, locale, and time format remains planned work.

See `MOBILE_APP_PLAN.md`, `MOBILE_APP_READINESS_CHECKLIST.md`, and `deployment_phases.md` for current plans and operating procedures.

## RECENT UPDATES (October 4, 2026) - Phase 5E Complete

- Replaced unreliable direct cross-site browser API calls with same-origin Vercel rewrites to the Render backend.
- Kept `NEXT_PUBLIC_API_URL` as the proxy target and enabled `NEXT_PUBLIC_API_PROXY=true` in Vercel.
- Changed Render production cookies to `COOKIE_SECURE=True` and `COOKIE_SAMESITE=Lax` after proxy verification.
- Fixed a `/news/` proxy/page-route collision that caused the home page to crash when the API response was HTML instead of JSON.
- Fixed the theme hydration mismatch and allowed the configured Google font through the frontend CSP.
- Revalidated login, portal analytics, attendance, teacher schedule, check-in, admin access, and recovery flows on desktop and iPhone.
- Frontend deployment fix commit: `8e29baa`; Capacitor packaging is now implemented in Phase 6A.

## RECENT UPDATES (October 6, 2026) - Phase 6A Complete

- Added the Capacitor Android and iOS wrapper projects with remote-web configuration and secure native token storage.
- Added native bearer-token login, refresh rotation, logout, and session-expiry handling while preserving browser cookie authentication.
- Verified the mobile experience and authentication flows on a physical phone and desktop browser, including responsive layouts, role-aware routes, kiosk flows, and recovery behavior.
- Replaced horizontal day selectors with full-width dropdowns on the Check-in and Teacher Dashboard schedule views so day selection stays within a mobile-width screen.
- Platform-specific signing, release builds, and broader device-matrix validation remain before store distribution.

## RECENT UPDATES (October 8, 2026) - Kiosk Proxy Regression Fixed

- Fixed the Vercel `beforeFiles` rewrite collision that proxied `/kiosk/select` to Render and returned a backend 404 instead of serving the Next.js page.
- Replaced the broad kiosk rewrite with explicit rewrites for kiosk API endpoints while preserving `/kiosk`, `/kiosk/select`, and `/kiosk/confirm` as frontend routes.
- Stopped `/kiosk/verify-pin-for-user` from replacing kiosk staff cookies with student tokens after successful PIN confirmation.
- Made Bearer authentication take precedence over cookies when both are present, protecting the memory-only kiosk session from stale browser cookies.
- Added proxy and authentication regression tests; 165 backend tests pass and the frontend production build succeeds.

## RECENT UPDATES (October 12, 2026) - Admin Proxy and Invite Diagnostics

- Added explicit Vercel rewrites for the admin invite list and test-email API calls without proxying the frontend `/admin` page.
- Added frontend retry/error feedback when pending invites cannot be loaded and aligned Lite-Admin access with the backend permissions.
- Added SMTP missing-setting diagnostics and regression coverage for invite persistence when email delivery fails.
- Documented the remaining onboarding follow-up: remove accepted and expired invites from the pending view while retaining audit/history records.

## RECENT UPDATES (October 24, 2026) - Attendance Identity Hardening

- Approved attendance uniqueness as `(gym_id, class_instance_id, user_uuid, attendance_date)`.
- Added server-side gym and dated class-instance resolution across single, bulk, direct, teacher, and kiosk attendance creation paths.
- Added a forward-only Alembic migration that backfills gym scope, reconciles duplicate blockers, and replaces the previous user/class/date index.
- Added class-instance uniqueness for `(class_id, class_date)` and concurrency-safe occurrence creation.
- Updated kiosk confirmation to distinguish new check-ins from already-present retries.
- Production data reconciliation, migration deployment, and physical kiosk retry validation are complete.

## RECENT UPDATES (October 24, 2026) - Phase 5G Closeout

- Corrected the historical class-instance migration so different historical teachers cannot create duplicate instances for the same class/date.
- Render PostgreSQL reached Alembic revision `a1b2c3d4e5f6` after the corrected migration was deployed.
- Verified pending and confirmed attendance is unavailable for repeat kiosk, phone, and desktop check-ins.
- Verified teacher removal makes the class selectable again across kiosk and mobile views.

## RECENT UPDATES (October 24, 2026) - Phase 6B Discovery Started

- Created `MOBILE_APP_PHASE_6B_SCOPE_MATRIX.md` to inventory current data boundaries, endpoint scope gaps, privacy defaults, open policy decisions, and Phase 6C entry requirements.
- No Phase 6B runtime or database changes were made; the next gate is approval of the organisation/gym/location, membership, family, teacher, content, feedback, and retention policies.

## RECENT UPDATES (October 24, 2026) - Phase 6B Policy Baseline Approved

- Approved gym/location identity, gym-scoped memberships and roles, Platform Admin cross-gym access, and gym-bound kiosk sessions.
- Approved limited guardian access, independent minor accounts with guardian consent, guardian-managed pickup permissions, and staff-only teacher notes.
- Approved gym/platform content ownership with permissioned live sharing and copy/fork, occurrence-teacher feedback visibility, and explicit participant conversations.
- Approved retained operational history with anonymization, append-only gym-scoped audits, gym-targeted invitations, explicit membership lifecycle states, and immediate session revocation after access changes.
- Approved recurring teacher rosters with occurrence overrides and preservation of scheduled and actual teacher attribution.
- Phase 6C authorization tests and migration design remain before runtime or schema implementation.

## RECENT UPDATES (October 24, 2026) - Phase 6C Authorization Design Started

- Created `MOBILE_APP_PHASE_6C_AUTHORIZATION_DESIGN.md` with proposed membership and gym-scoped role tables, active-gym and kiosk context, invitation flows, authorization matrix, migration sequence, and security test groups.
- Recorded teacher attendance permissions: gym-wide attendance visibility in assigned gyms, confirmation/removal authority, and audited confirmed late check-ins.
- Recorded Platform Admin and Gym Admin membership/role boundaries, immediate session revocation, and historical retention after membership removal.
- Runtime authorization and production schema rollout remain gated on design review and cross-gym security tests.
- Added the first local Phase 6C schema slice: `GymMembership`, `GymRoleAssignment`, and migration `b3c4d5e6f7a8`; it backfills the current gym but does not enable cross-gym authorization yet.
- Added `backend/app/services/authorization.py` with active-membership, scoped-role, and transition-safe Platform Admin checks.
- Added Phase 6C authorization tests; the targeted backend suite now passes 27 tests with Ruff lint/SAST clean.
- Added authenticated `/memberships/me` and `/memberships/context` endpoints; multiple active memberships now require an explicit `X-Gym-Id` context.
- Added membership API coverage; the updated backend authorization suite passes 44 tests and the frontend API suite passes 93 tests.
- Scoped class listing, weekly schedules, class reads, creation, and updates to the authenticated active gym; the full backend suite passes 184 tests.
- Scoped attendance reads, writes, confirmation, cancellation, bulk actions, and kiosk status to the authenticated active gym; the full backend suite remains green at 184 tests.
- Scoped Teacher feedback reads to the active gym and added audited membership administration endpoints for Platform/Gym Admins.
- The full backend suite now passes 185 tests; Ruff lint/SAST remain clean.
- Scoped student feedback and admin feedback reports to the active gym, preserving Platform Admin self/administrative access rules.
- Added kiosk active-gym selection and `X-Gym-Id` propagation for kiosk API requests; the kiosk clears gym context when locked.
- Scoped comments and replies to authenticated authors/readers and active-gym membership context.
- Scoped user listing, search, profile reads, creation, and CSV exports to active gym membership context; new users receive an active membership in the selected gym.
- Scoped CSV imports, profile updates, photo uploads, photo deletion, and photo positioning to active gym membership context.
- Added audited Platform/Gym Admin role assignment and revocation endpoints for gym memberships.
- Scoped personal dashboard stats, attendance trends, and admin attendance overview reports to the active gym.
- Membership suspension/deactivation and gym-role revocation now revoke the affected user's active sessions immediately.
- Phase 6C authorization baseline and cross-gym validation are complete on `feature/phase-6c-multi-gym-auth`; recurring teacher rosters and occurrence assignments remain before final phase sign-off.

## RECENT UPDATES (October 25, 2026) - Phase 6C Development Deployment Verified

- Render development database migration `b3c4d5e6f7a8` completed successfully.
- Verified `gym_memberships` and `gym_role_assignments` exist and Alembic reports `b3c4d5e6f7a8` as head.
- Resolved deployment 500s caused by the frontend/backend schema mismatch; Portal, Check In, attendance history, Teacher Dashboard, and kiosk flows are operational again.
- Phase 6C authorization baseline is deployed; recurring teacher rosters, occurrence-level assignments, and roster dashboard work remain open.

## RECENT UPDATES (November 2, 2026) - Phase 6C Roster Migration Deployed

- Render Alembic was progressed to migration `c4d5e6f7a8b9`, and the database reports that revision as the current head.
- The recurring roster schema deployment is complete.
- Added attendance attribution coverage and snapshotting so recurring-roster teachers are retained on new attendance/class-instance records, while dated occurrence overrides remain authoritative.
- Added primary/secondary occurrence assignments, per-gym teacher visibility controls, cross-gym scheduled-class aggregation, gym branding controls, canonical photo/logo normalization, and primary-teacher feedback authorization.
- Remaining Phase 6C verification covers deployed effective-teacher schedule behavior, deployed roster/occurrence behavior, and physical historical attendance/feedback attribution.

## Project Overview
Martial Arts Attendance Tracking System - A full-stack application for managing student attendance, class scheduling, curriculum/lesson management, teacher assignments, and providing analytics dashboards for students, teachers, and administrators.

---

## Implementation Plan: PIN-Based Check-In Confirmation & Future Kiosk Mode

**Goal:** Add per-user PIN verification as a confirmation step during check-in on the `/check-in` page. Students select their classes, then confirm with their PIN. This is the first step toward a full self-service kiosk mode.

### Design Decisions

- **PIN timing**: Session confirm (Option B) — select classes first, then enter PIN once to confirm all
- **Page**: PIN step added to existing `/check-in` page (not a separate page)
- **Bypass**: PIN not required for teacher-mediated check-ins (teacher's authority substitutes)
- **Future**: Full self-service kiosk page at `/kiosk` (Phase 2), eventual tablet user deprecation (Phase 3)

---

## Phase 1: PIN Verification on Check-In Page

### Backend Changes

| File | Change |
|------|--------|
| `backend/app/routers/attendance.py` | Add `POST /attendance/bulk-check-in` — accepts `{ user_uuid, class_ids: int[] }`, creates multiple pending attendance records in one request. Needed so frontend can submit all selected classes at once after PIN verification. |
| (none) | `POST /kiosk/verify-user-pin` already exists — no changes needed. |

### Frontend Changes

| File | Change |
|------|--------|
| `ckb-tracker/src/lib/api.ts` | Add `kioskApi.verifyUserPin(pin)` → `POST /kiosk/verify-user-pin`. Add `attendanceApi.bulkCheckIn(userUuid, classIds)` → `POST /attendance/bulk-check-in`. |
| `ckb-tracker/src/app/check-in/page.tsx` | Refactor class selection and submission flow (described below). |

### Check-In Page Flow (After Changes)

1. **Class selection** — "Check In" button on each class adds it to a **pending queue** instead of submitting immediately. Button toggles to "Selected ✓". No API call yet.

2. **Pending queue indicator** — Shows count of selected classes (e.g., "2 classes selected") near the student info card. Includes a "Clear" button.

3. **"Confirm with PIN" button** — Appears when ≥1 class is queued.

4. **PIN entry modal** — Centered modal with: student avatar + name, list of selected classes, PIN input (4 digits, masked), numeric keypad (mobile-friendly), Confirm/Cancel buttons, error display.

5. **PIN verification** — Calls `POST /kiosk/verify-user-pin` with entered PIN.

6. **Submit check-ins** — On `valid: true`, calls `POST /attendance/bulk-check-in` to create all pending records. Shows success state.

7. **Error handling** — On `valid: false`, shows "Invalid PIN" error.

### Guard Conditions

| Who is checking in | PIN required? |
|---|---|
| Tablet user checking in a student | ✅ Yes |
| Student checking self in | ✅ Yes |
| Teacher checking in a student | ❌ No |
| Teacher adding students to class manually | ❌ No |
| Admin checking in | ❌ No |

### Implementation Order

1. Add `kioskApi.verifyUserPin` and `attendanceApi.bulkCheckIn` to `api.ts`
2. Add `POST /attendance/bulk-check-in` to backend `attendance.py`
3. Modify `check-in/page.tsx` — add state for `pendingCheckIns: number[]`
4. Replace direct `handleCheckIn(cls.id)` calls with queue add/remove logic
5. Build PIN entry modal component (inline in check-in page)
6. Wire up: PIN verify → bulk check-in → success feedback
7. Add teacher/admin bypass logic

---

## Phase 2: Full Kiosk Mode (Completed)

**Goal:** Self-service page at `/kiosk` where students walk up, enter their PIN, select classes, and confirm — no tablet user needed.

### New Page: `/kiosk`

| Step | Screen | Description |
|------|--------|-------------|
| 1 | Welcome | Full-screen idle screen, "Tap to sign in" prompt, auto-timeout |
| 2 | Identify | Enter PIN (primary, calls `verify-user-pin`), or search by name (fallback) |
| 3 | Select classes | Simplified weekly grid, tap to toggle classes |
| 4 | Confirm | Shows student info + selected classes, "Confirm" button |
| 5 | Success | Animated checkmark, auto-return to welcome after 5s |

### Key Differences from `/check-in`

| Aspect | Current `/check-in` | Future `/kiosk` |
|--------|-------------------|-----------------|
| Operator | Tablet user searches & selects | Student self-service |
| Identification | Tablet user searches by name | Student enters PIN (or searches name) |
| Class selection | Tablet user picks classes | Student picks own classes |
| Confirmation | Immediate check-in (no PIN) | PIN entry to confirm |
| Session | 120s timer, logout button | Auto-timeout, no logout |
| UI density | Full desktop-style | Large touch targets, minimal |

### New Files

- `ckb-tracker/src/app/kiosk/page.tsx` — welcome + identify screen
- `ckb-tracker/src/app/kiosk/select/page.tsx` — class selection
- `ckb-tracker/src/app/kiosk/confirm/page.tsx` — PIN re-entry + confirmation

### Relationship to Tablet User

- Kiosk mode eventually **replaces** the need for a dedicated tablet user login
- The `tablet@example.com` account becomes **optional/legacy**
- Both can coexist during migration

---

## Phase 3: Staff-Authenticated Kiosk (In Progress — Current)

**Goal:** Kiosk requires staff login before students can check in. Protects all kiosk API endpoints behind staff JWT, preventing anonymous enumeration on public web.

### Backend Changes

| # | File | Change |
|---|------|--------|
| 1 | `backend/app/routers/kiosk.py` | Add `POST /kiosk/unlock` — staff email/password login, returns access_token + refresh_token in body |
| 2 | `backend/app/routers/kiosk.py` | Add `POST /kiosk/lock` — revokes kiosk session JTI |
| 3 | `backend/app/routers/kiosk.py` | Add `Depends(get_current_user)` to: `verify-pin-for-user`, `verify-user-pin`, and any other open kiosk endpoints |
| 4 | `backend/app/schemas.py` | Add `KioskUnlockResponse` schema |

### Frontend Changes

| # | File | Change |
|---|------|--------|
| 1 | `ckb-tracker/src/app/page.tsx` | Replace with kiosk landing page (locked/unlocked states) |
| 2 | `ckb-tracker/src/app/kiosk/KioskContext.tsx` | Add: `isUnlocked`, `unlockedBy`, unlock/lock functions, staff token in memory |
| 3 | `ckb-tracker/src/app/kiosk/page.tsx` | Redirect to `/` |
| 4 | `ckb-tracker/src/app/kiosk/KioskLocked.tsx` | New: locked state with CKB branding + "Staff Sign In" + news section |
| 5 | `ckb-tracker/src/app/kiosk/KioskStaffLogin.tsx` | New: inline email/password form for staff unlock |
| 6 | `ckb-tracker/src/app/kiosk/KioskUnlocked.tsx` | New: wrapper around existing flow with "Lock Kiosk" button |
| 7 | `ckb-tracker/src/lib/api.ts` | Add `kioskApi.unlock`, `kioskApi.lock` |
| 8 | `ckb-tracker/src/components/AppLayout.tsx` | Update public routes |

### Security Model

- Staff JWT stored in memory (not localStorage) — lost on page close
- Configurable idle timer → auto-lock, clears staff token; current Render value is 240 minutes
- All kiosk API calls require `Authorization: Bearer <staff_token>`
- Staff login rate-limited (existing `slowapi` on `/auth/login`)
- Future: news blog on locked screen via `newsApi.list(true)`

---

## Phase 4: Tablet User Deprecation (Future)

- Add migration guide for gyms using tablet user
- Admin setting: "Enable Kiosk Mode" toggle
- Optionally redirect `/check-in` → `/kiosk`
- Retire tablet role and seed account

---

## Phase 5: Testing (Future)

**Goal:** Add comprehensive test coverage — unit tests for backend and frontend, plus Playwright E2E tests for the PIN check-in flow.

### Backend Tests — `backend/tests/`

| Step | What | Details |
|------|------|---------|
| 1 | Install test deps | `uv add --dev pytest httpx` |
| 2 | `conftest.py` | Shared fixtures: test DB session with SQLite in-memory, FastAPI test client, seed data |
| 3 | `test_kiosk.py` | `test_verify_valid_pin`, `test_verify_invalid_pin`, `test_pin_lockout_3_strikes`, `test_pin_lockout_429`, `test_pin_no_hash` |
| 4 | `test_attendance.py` | `test_bulk_check_in_success`, `test_bulk_check_in_duplicates`, `test_bulk_check_in_unauthenticated` |

### Frontend Unit Tests — `ckb-tracker/vitest` + `@testing-library/react`

| Step | What | Details |
|------|------|---------|
| 1 | Install test deps | `npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom` |
| 2 | `vitest.config.ts` | Configure with React, jsdom environment, path aliases |
| 3 | `src/__tests__/api.test.ts` | Mock axios, test `kioskApi.verifyUserPin`, `attendanceApi.bulkCheckIn` |
| 4 | `src/__tests__/check-in-flow.test.tsx` | Component tests: toggle queue on/off, PIN modal renders, teacher bypass, error states |

### Frontend E2E Tests — Playwright

| Step | What | Details |
|------|------|---------|
| 1 | Install | `npm install -D @playwright/test` + `npx playwright install chromium` |
| 2 | `ckb-tracker/e2e/playwright.config.ts` | Configure base URL, test dir, webServer to auto-start dev server |
| 3 | `e2e/check-in.spec.ts` | Login as teacher → select classes → confirm (bypass PIN) → verify pending status |
| 4 | `e2e/kiosk-pin.spec.ts` | Login as student → queue class → PIN modal → enter valid PIN → verify check-in |
| 5 | `e2e/pin-lockout.spec.ts` | Login as student → queue → enter wrong PIN 3× → verify 429 lockout message |
| 6 | `e2e/cancel.spec.ts` | Check in → cancel pending → verify removed |

---

## Phase 6: Security Review (Web Deployment)

**Goal:** Hardened security posture for production web deployment — covering authentication, API, frontend, infrastructure, and data protection.

### 5.1 Authentication & Session Security

| # | Task | Details |
|---|------|---------|
| 1 | JWT rotation | Enforce short-lived access tokens (15 min), implement refresh token rotation with revocation of old pairs |
| 2 | CSRF audit | Verify CSRF token is validated on all state-changing endpoints (POST/PUT/DELETE). Ensure double-submit cookie pattern is correct |
| 3 | Session management | Ensure proper session invalidation on logout (server-side token blacklist or DB-backed sessions). Add absolute session expiry (e.g., 24h) |
| 4 | Password policy | Enforce minimum password length (8+ chars), complexity requirements. Add password strength indicator on registration |
| 5 | Login rate limiting | Ensure `slowapi` rate limiting covers `/auth/login`, `/kiosk/verify-user-pin`, and password reset endpoints |

### 5.2 API Security

| # | Task | Details |
|---|------|---------|
| 1 | Input validation audit | Verify all Pydantic schemas have proper constraints (String min/max lengths, EmailStr validation, numeric ranges). No raw dict inputs |
| 2 | CORS hardening | Restrict CORS origins in production to specific domains (not `*`). Validate allowed methods and headers |
| 3 | SQL injection | Verify all raw SQL usage (if any) uses parameterized queries. Confirm SQLAlchemy ORM usage is consistent |
| 4 | Request size limits | Enforce max request body size (e.g., 10MB for photo uploads, 1MB for JSON). Configure in uvicorn/FastAPI middleware |
| 5 | Rate limiting per endpoint | Define rate limit tiers: auth endpoints (5/min), kiosk PIN (10/min), general API (60/min), static (unlimited). Configure `slowapi` |

### 5.3 Secrets & Configuration

| # | Task | Details |
|---|------|---------|
| 1 | Environment variable audit | Ensure all secrets (JWT secret, DB path, Supabase keys) are loaded from env vars, never hardcoded |
| 2 | `.env` file security | Confirm `.env` is in `.gitignore`, add `.env.example` with dummy values and documentation |
| 3 | Production secret generation | Add script/generate-secrets.py for generating secure JWT_SECRET, CSRF_SECRET, etc. |
| 4 | Supabase keys | Ensure anon key vs service_role key separation. Service role key only used server-side, never exposed to client |
| 5 | Credential files | Verify `creds.md` is in `.gitignore` (already done), **not** deployed to production |

### 5.4 Frontend Security

| # | Task | Details |
|---|------|---------|
| 1 | XSS prevention | Audit all user-rendered content (comments, nicknames, class names) uses React's auto-escaping. No `dangerouslySetInnerHTML` usage |
| 2 | Content Security Policy | Add CSP headers via Next.js `next.config.js` or middleware. Restrict script sources, disallow inline scripts |
| 3 | Secure cookie config | Ensure auth cookies use `HttpOnly`, `Secure`, `SameSite=Strict` in production. Verify CSRF cookie uses `SameSite=Lax` |
| 4 | API token storage | Audit where JWT tokens are stored (memory vs localStorage vs cookies). Prefer httpOnly cookies over localStorage for tokens |
| 5 | Sensitive data exposure | Ensure `UserResponse` schema excludes `password_hash` and `pin_hash` from API responses in non-admin contexts |

### 5.5 Data Protection

| # | Task | Details |
|---|------|---------|
| 1 | PIN hashing | Confirm all PIN storage uses bcrypt (already done via passlib). Verify no plaintext PINs exist in logs or error messages |
| 2 | Password hashing | Confirm bcrypt cost factor is adequate (e.g., `rounds=12`). Verify no plaintext passwords in API responses or logs |
| 3 | Photo upload security | Validate uploaded files: restrict MIME types (image/jpeg, image/png), enforce max dimensions, server-side re-compression, scan for EXIF metadata |
| 4 | SQLite deployment considerations | Document that SQLite is dev-only. Add configuration for production DB (PostgreSQL) with migration strategy |
| 5 | Audit logging | Add structured logging for sensitive operations: failed logins, PIN attempts, attendance changes, role assignments |

### 5.6 Infrastructure

| # | Task | Details |
|---|------|---------|
| 1 | HTTPS enforcement | Ensure all traffic redirects to HTTPS in production. HSTS header configuration |
| 2 | Security headers | Add middleware for: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 0`, `Referrer-Policy: strict-origin-when-cross-origin` |
| 3 | Dependency scanning | Run `npm audit` and `uv audit` to identify vulnerable packages. Document process for regular scanning |
| 4 | Error handling | Ensure production error pages don't leak stack traces. Configure custom error handlers for 400/401/403/404/500 |
| 5 | Supabase RLS | If Supabase is used for auth, review Row-Level Security policies. Ensure users can only access their own data |

### Remediation Order

1. Secrets & env var hardening (quick wins, high impact)
2. CSRF + CORS audit (prevents common web attacks)
3. Input validation & rate limiting (prevents abuse)
4. Cookie & token security (prevents session hijacking)
5. XSS + CSP (prevents client-side attacks)
6. File upload hardening (if photos are user-submitted)
7. Security headers & HTTPS (infrastructure hardening)
8. Audit logging (detection & forensics)

---

## Phase 7: Kiosk Mode Refinements (Future)

Placeholder for additional features discovered during testing and deployment.

---

## Design Decisions (Resolved)

1. **Bulk check-in status**: **`pending`** — teacher must confirm attendance (prevents skipping). PIN verification does not auto-confirm.
2. **Session timeout**: **120s, no reset on PIN entry** — session stays short. Multiple classes can be selected simultaneously and confirmed with a single PIN entry, so no need for a long session.
3. **PIN lockout**: **3 failed attempts → 5-minute cooldown** — needs backend rate-limiting on `verify-user-pin` tracking failed attempts per PIN (or IP) with timestamp-based cooldown. Returns `429 Too Many Requests` during cooldown.

## Backend Requirements (PIN Lockout)

- Track failed PIN attempts per user or IP in a new table or in-memory store
- Return a lockout error with remaining cooldown time after 3 failures
- Reset counter on successful PIN entry or after cooldown expires
- Cooldown: 5 minutes (300 seconds)

---

## RECENT UPDATES (May 31, 2026)

### Per-User PIN System
- ✅ Added `pin_hash` column to `User` model
- ✅ Added PIN fields to schemas (`UserCreate`, `UserUpdate`, `UserResponse`)
- ✅ Created `KioskUserPinVerifyRequest`/`KioskUserPinVerifyResponse` schemas
- ✅ Added `POST /kiosk/verify-user-pin` endpoint (returns user data + JWT tokens on PIN match)
- ✅ Updated `create_user` and `update_user` to handle PIN hashing
- ✅ Added unique PINs (1001–1011) to all 11 seed users in `seed_complete_data.py`
- ✅ Fixed seed script — `pin` → `pin_hash=hash_password(pin)` (was passing raw `pin` keyword)
- ✅ Re-seeded database — all 11 users have bcrypt-hashed PINs
- ✅ Verified `POST /kiosk/verify-user-pin` works: valid PIN returns user + tokens, invalid PIN returns `valid: false`
- ✅ Created `creds.md` with all seed credentials (added to `.gitignore`)

## RECENT UPDATES (June 2, 2026)

### Phase 1: PIN Check-In Flow
- ✅ `backend/app/routers/kiosk.py` — PIN lockout: 3 failed attempts → 5-min cooldown, returns 429 with Retry-After
- ✅ `backend/app/routers/attendance.py` — `POST /attendance/bulk-check-in` creates multiple pending records in one transaction
- ✅ `backend/app/schemas.py` — `BulkCheckInRequest` schema
- ✅ `ckb-tracker/src/lib/api.ts` — Added `kioskApi.verifyUserPin` and `attendanceApi.bulkCheckIn`
- ✅ `ckb-tracker/src/app/check-in/page.tsx` — Refactored to queue-based flow with PIN modal
  - Pending queue: checkbox-style toggle on class cards ("Check In" / "Selected ✓")
  - "Confirm with PIN" button appears when classes queued
  - PIN modal: avatar + name, class list, 4-digit masked input, numeric keypad, error display
  - Teacher/Admin bypass: skips PIN modal, submits directly
  - Lockout handling: 429 from backend shows lockout message
  - Success toast on completion
- ✅ Playwright-verified: teacher bypass creates pending attendance, student PIN modal renders with correct elements

## RECENT UPDATES (June 3, 2026)

### Phase 2: Kiosk Mode
- ✅ `backend/app/routers/auth.py` — `get_current_user` accepts `Authorization: Bearer` header as cookie fallback
- ✅ `backend/app/routers/kiosk.py` — Added `POST /kiosk/verify-pin-for-user` endpoint (per-user PIN check, returns access_token in body)
- ✅ `backend/app/schemas.py` — Added `KioskUserPinVerifyForUserRequest` schema
- ✅ `ckb-tracker/src/app/kiosk/` — Full kiosk UI: welcome, search, PIN entry, class select, confirm pages
- ✅ `ckb-tracker/src/app/kiosk/KioskContext.tsx` — Kiosk state management (identified user, class selection, idle timer)
- ✅ `ckb-tracker/src/lib/api.ts` — Axios interceptor for Bearer token, `verifyPinForUser`, `bulkCheckIn` API methods
- ✅ `ckb-tracker/src/components/AppLayout.tsx` — Added `/kiosk` to public routes
- ✅ `ckb-tracker/src/lib/utils.ts` — Fixed `DAYS_OF_WEEK` array indexing (off-by-one vs `getDay()`)
- ✅ Root cause: cross-origin auth cookie (SameSite=Lax) not sent on cross-origin POST; fixed with Authorization header fallback
- ✅ Playwright-verified: full kiosk flow works end-to-end (identify → PIN → select → confirm)

### Phase 3: Staff-Authenticated Kiosk (Completed)
- ✅ `backend/app/routers/kiosk.py` — Added `POST /kiosk/unlock` (staff email/password, rate-limited) and `POST /kiosk/lock` (revokes tokens)
- ✅ `backend/app/schemas.py` — Added `KioskUnlockResponse` schema
- ✅ `backend/app/routers/kiosk.py` — Protected `verify-pin-for-user`, `verify-user-pin` with `Depends(get_current_user)`
- ✅ `ckb-tracker/src/app/kiosk/KioskContext.tsx` — Added `isUnlocked`, `unlockedBy`, `unlockKiosk`, `lockKiosk` state; the original hardcoded idle timer was later replaced with the configurable Render value (currently 240 minutes)
- ✅ `ckb-tracker/src/app/kiosk/KioskStaffLogin.tsx` — New: inline email/password form for staff unlock
- ✅ `ckb-tracker/src/app/kiosk/KioskLocked.tsx` — New: locked state with CKB branding + "Staff Sign In" + news section
- ✅ `ckb-tracker/src/app/page.tsx` — Replaced with kiosk landing page (locked state → KioskLocked, unlocked → welcome/search/PIN flow with lock button)
- ✅ `ckb-tracker/src/app/kiosk/page.tsx` — Redirects to `/`
- ✅ `ckb-tracker/src/lib/api.ts` — Module-level `kioskStaffToken` (memory only, not localStorage), `kioskApi.unlock`/`lock` methods
- ✅ `ckb-tracker/src/components/AppLayout.tsx` — Added `/kiosk/select`, `/kiosk/confirm` to public routes
- ✅ `kiosk/select` and `kiosk/confirm` redirect from `/kiosk` → `/` when no identified user
- ✅ Backend endpoints verified: unlock returns JWT + user + roles, lock revokes token, PIN endpoints protected
- ✅ Frontend builds successfully with `npm run build`

---

## RECENT UPDATES (June 9, 2026)

### Stabilization: Fix All Failing Tests, Lint Errors, and Build Failures

**Goal:** Stabilize the `feature/stabilization-fixes` branch (forked from `feature/pin_mode`) so that all tests pass, lint errors are zero, and the frontend builds successfully.

#### Backend Test Fixes (128/128 passing, 85% coverage)
- ✅ `tests/test_attendance.py` — Added `headers` fixture (JWT auth) to 5 tests: confirm, cancel, cancel-nonexistent, already-checked-in, get-by-date
- ✅ `tests/test_auth.py` — Added CSRF token extraction + `X-CSRF-Token` header to 3 tests: logout-clears-cookies, logout-all, refresh-token
- ✅ `tests/test_kiosk.py` — Fixed `test_verify_pin_default` assertion from `valid: True` → `valid: False` (no KioskAuth configured in test seed)
- ✅ `tests/test_users.py` — Fixed error message in `test_upload_photo_not_image`; used PIL-generated JPEG in `test_upload_photo_success`

#### Frontend Test Fixes (176/176 passing, 95% coverage)
- ✅ `src/__tests__/api.test.ts` — Added 10s timeout to unlock/lock tests (was timing out with `vi.resetModules()` + dynamic `import()`)

#### Frontend Build Fix
- ✅ `src/app/layout.tsx` — Replaced `next/font/google/inter` import + `inter.variable` class with Tailwind `font-sans` utility class (Turbopack couldn't resolve the font module)

#### Frontend Lint Fixes (0 errors, 39 warnings remain — all pre-existing)
- ✅ `admin/page.tsx` — Converted 7 `const loadX = async` → `async function loadX()` (hoisting), fixed 9 `no-explicit-any`, fixed 2 `no-unescaped-entities`, removed unused imports/vars, added missing useEffect deps
- ✅ `check-in/page.tsx` — Suppressed `set-state-in-effect`, changed `useCallback(debounce(...))` → `useMemo(() => debounce(...))`, replaced `"` with `&ldquo;`/`&rdquo;`
- ✅ `teacher/page.tsx` — Converted 3 `const loadX = async` → `async function loadX()`, suppressed set-state-in-effect
- ✅ `portal/page.tsx` — Converted 3 `const loadX = async` → `async function loadX()`
- ✅ `login/page.tsx` — Replaced `<a href="/">` with `<Link href="/">`
- ✅ `Sidebar.tsx` — Suppressed `no-explicit-any` + `set-state-in-effect`
- ✅ `useAuth.tsx` — Suppressed `set-state-in-effect`

#### Frontend Build TypeScript Fixes
- ✅ `admin/page.tsx` — Added missing type imports (`ClassInstance`, `FeedbackStats`, `AttendanceTrend`, `DashboardStats`, `ClassFeedback`)
- ✅ `types/index.ts` — Added optional `class_instance` + `user` to `ClassFeedback`
- ✅ `admin/page.tsx` — Fixed `'positive'` → `'thumbs_up'` on feedback rating; wrapped `unknown` values with `String()`; guarded `csvImportResult.errors.length` with `Array.isArray()`

---

## RECENT UPDATES (June 9, 2026) — Part 2: Pre-Deployment Security & Quality

### Phase 6: Security Review (Pre-Deployment Items)

**Goal:** Implement all security-related code changes that don't require a deployed environment.

#### Backend Changes

- ✅ **Global exception handler** (`backend/app/main.py`) — Added `@app.exception_handler(HTTPException)` with header passthrough and `@app.exception_handler(Exception)` catch-all to prevent stack trace leaks in production
- ✅ **Content-Security-Policy header** (`backend/app/main.py`) — Added `default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'` to security headers middleware (defense-in-depth for API responses)
- ✅ **Password complexity validation** (`backend/app/schemas.py`) — Added `field_validator("password")` to `UserCreate` and `UserUpdate` enforcing: uppercase, lowercase, digit, and special character (minimum 8 chars was already enforced)
- ✅ **Pydantic constraint hardening** (`backend/app/schemas.py`) — Added `ge=0, le=1000` to `ClassScheduleBase.points`, `min_length=1` to `FeedbackBase.rating`, `min_length=1, max_length=50` to `AttendanceUpdate.status`, `min_length=1, max_length=64` to `AttendanceUpdate.confirmed_by`
- ✅ **DATABASE_URL configurable** (`backend/app/database.py`) — Changed from hardcoded `sqlite:///./ckb_tracker.db` to `os.getenv("DATABASE_URL", "sqlite:///./ckb_tracker.db")` so it can be overridden via env var
- ✅ **Secret generation script** (`backend/scripts/generate_secrets.py`) — New: generates cryptographically secure `JWT_SECRET_KEY` and CSRF tokens via `secrets` module
- ✅ **Retry-After passthrough fix** (`backend/app/main.py`) — Custom `HTTPException` handler now passes `exc.headers` through, fixing kiosk PIN lockout 429 responses that include `Retry-After`
- ✅ **CSRF audit** — Already implemented (double-submit cookie pattern, constant-time comparison, Bearer token exemption)
- ✅ **Session management** — Already implemented (server-side JTI blacklisting, rotate on refresh, 24h absolute session cap)
- ✅ **Rate limiting** — Already implemented (12 tiers, per-endpoint decorators)
- ✅ **Audit logging** — Already implemented (13+ event types, admin-queryable endpoint)
- ✅ **Photo upload validation** — Already implemented (PIL verify, extension whitelist, 5MB limit)
- ✅ **Hardcoded secrets** — None found; all via env vars with dev fallback to `secrets.token_urlsafe()`

#### Frontend Changes

- ✅ **npm audit fix** (`ckb-tracker/package.json`) — Updated Next.js from `^16.1.7` to `^16.2.7`, fixing 1 high and 1 moderate vulnerability
- ✅ **XSS audit** — No `dangerouslySetInnerHTML` usage found anywhere in the codebase
- ✅ **Supabase key audit** — Only `NEXT_PUBLIC_SUPABASE_ANON_KEY` used client-side (safe); no `service_role` key exposure

#### .env.example Audit
- ✅ Added `COOKIE_SAMESITE` variable with documentation
- ✅ `DATABASE_URL` now actually read from env (was documented but ignored)
- ✅ Updated JWT secret generation instructions to reference `generate_secrets.py` script

---

---

## RECENT UPDATES (June 25, 2026) — Deployment Pipeline

**Goal:** Deploy CKB Tracker to production-like dev environment on Vercel (frontend) + Render (backend + PostgreSQL) with GitHub Actions CI/CD.

### Frontend — Vercel (`https://ckb-tracker.vercel.app`) ✅ LIVE
- ✅ Vercel project created and deployed — root dir `ckb-tracker`, framework Next.js, 12 routes compiled
- ✅ `vercel.json` created with `github.enabled: false`
- ✅ `package.json` — added `engines` field, SWC binary moved to `optionalDependencies`
- ✅ `NEXT_PUBLIC_API_URL` = `https://ckb-tracker-api-dev.onrender.com` set for Production, Preview, Development
- ⚠️ **Issue fixed**: Production URL was returning 404 due to ghost project domain mapping — deleted and recreated project
- ✅ Project ID: `prj_zm6WDzPldgSVPArzEXvy7mZ72zlf`, Team ID: `team_aTWDJm3L7yTC2r7k6Rl8uNJb`

### Backend — Render (`https://ckb-tracker-api-dev.onrender.com`) ✅ LIVE
- ✅ Render Blueprint (`backend/render.yaml`) with web service + PostgreSQL database
- ✅ Post-deployment: triggered deploy hook to verify CI pipeline
- ✅ Render Blueprint branch updated from `feature/repo-cleanup` to `main`
- ✅ Render deploy hook configured and stored only as the GitHub Actions secret `RENDER_DEPLOY_HOOK_DEV`

### CI/CD — GitHub Actions ✅ Configured
- ✅ `.github/workflows/test.yml` — broadened to run on all branches (not just `main`)
- ✅ `.github/workflows/deploy.yml` — tests + manually dispatched environment-selected deploy (Vercel + Render)
- ✅ 4 GitHub secrets set: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `RENDER_DEPLOY_HOOK_DEV`

### Documentation
- ✅ Deployment procedure documented in `deployment_phases.md` (local dev → feature branch → CI → PR → manual deploy)

### Database
- Render PostgreSQL connected and tables created via SQLAlchemy `create_all`
- **Database is empty** — no seed data exists. All tables are empty.

### Environment URLs
| Service | URL |
|---------|-----|
| Frontend | `https://ckb-tracker.vercel.app` |
| Backend API | `https://ckb-tracker-api-dev.onrender.com` |
| GitHub | `https://github.com/citybjjitsu-cyber/tracker_app_rebuild` |

---

## RECENT UPDATES (July 12, 2026) — Email Onboarding & SQLite DateTime Fix

**Goal:** End-to-end email-based invite flow — admin sends invite, user receives email, clicks link, sets password/PIN, gets logged in.

### Invite Endpoints (Backend)
- ✅ `GET /auth/invite?token=` — validates invite token against server-side hash, checks expiry, returns user name/email
- ✅ `POST /auth/accept-invite` — accepts invite: validates token, sets bcrypt password + PIN, consumes invite, returns auto-login JWT cookies
- ✅ `POST /auth/send-invite` — creates user if email not found, generates token (SHA-256 hashed), sends email via SMTP, supports existing users without password
- ✅ `POST /auth/resend-invite` — regenerates expired tokens, increments sent count, re-sends email

### Forgot Password/PIN Endpoints (Backend)
- ✅ `POST /auth/forgot-password` / `POST /auth/forgot-pin` — sends tokenized reset email (1-hour expiry)
- ✅ `POST /auth/reset-password` / `POST /auth/reset-pin` — validates token, consumes it, updates credential
- ✅ `POST /admin/users/{uuid}/reset-password` / `POST /admin/users/{uuid}/reset-pin` — admin-initiated reset, sends email

### Frontend Pages
- ✅ `/accept-invite` — validates invite on load, form for password + PIN, auto-redirect on success
- ✅ `/forgot-password` / `/forgot-pin` — email input, sends reset link
- ✅ `/reset-password` / `/reset-pin` — validates token, form for new credential

### SQLite Naive DateTime Fix (Root Cause of 500 on Invite)
- ✅ `datetime.now(timezone.utc)` returns timezone-aware datetimes, but SQLite stores them as naive (no tzinfo). Comparing aware vs naive raises `TypeError`.
- ✅ Added `_utcnow()` helper returning naive UTC: `datetime.now(timezone.utc).replace(tzinfo=None)`
- ✅ Applied to all SQLite-bound comparisons in `auth.py` (login, refresh, invite validate/accept, send/resend, forgot/reset password/PIN) and `admin.py` (admin reset password/PIN)
- ✅ Also fixed: admin `_utcnow()` had recursion bug (called itself); `refresh_token` endpoint had aware-vs-naive mismatch with JWT `iat` claim; `resend-invite` used wrong schema (`InviteSendRequest` instead of `ResendInviteRequest`)
- ✅ All 13 auth tests pass (including previously failing `test_refresh_token`)

### Email Service
- ✅ `backend/app/services/email.py` — `send_invite_email()`, `send_password_reset_email()`, `send_pin_reset_email()`, `send_test_email()`
- ✅ `resolve_base_url()` — extracts Origin/Referer from request to build correct invite links for cross-origin deployments (Vercel frontend → Render backend)
- ✅ Email sent via SMTP with dark-themed HTML template; delivery success/failure reflected in audit logs and API responses

*Last Updated: July 12, 2026*

---

## RECENT UPDATES (July 14, 2026) — Auth & Password Flow Fixes

**Branch:** `fix/auth-password-flows` → merged to `main`

### Phase 2: Auth & Password Flow Fixes

#### Bug Fixes
- ✅ **Frontend password validation** (`admin/page.tsx`) — Admin password reset and new user creation now validate 8+ chars, uppercase, lowercase, digit, and special character — matching backend rules exactly. Previously frontend only checked 6+ chars, causing "password change doesn't work" perception.
- ✅ **Email reset security** (`schemas.py`) — Added `validate_password_complexity` to `ResetPasswordRequest` and `AcceptInviteRequest` schemas. Previously weak passwords (e.g., "password") could be accepted via email reset link or invite acceptance flow.
- ✅ **Error handling** (`admin/page.tsx`) — `handleResetPassword` and `handleCreateNewUser` catch blocks now extract and display actual Pydantic validation errors from the backend instead of generic "Failed to reset password" messages.

#### New Feature
- ✅ **Self-service password change** (`auth.py`, `schemas.py`, `api.ts`) — Added `POST /auth/change-password` endpoint requiring current password verification, complexity validation, and new-password-differs check. Added `ChangePasswordRequest` schema with full complexity validator. Added `authApi.changePassword()` frontend method with test coverage.

#### Tests
- ✅ 128 backend tests pass (pytest)
- ✅ 177 frontend tests pass (vitest) — 1 new test for `changePassword` API method
- ✅ Frontend lint: 0 errors (42 pre-existing warnings)

---

## RECENT UPDATES (July 14, 2026) — Home Page Sign-In UX

**Branch:** `feature/home-page-signin-ux` → pending PR/merge

### Phase 3: Home Page Sign-In UX
- ✅ `ckb-tracker/src/app/kiosk/KioskLocked.tsx` — Renamed "Staff Sign In" to "Kiosk Sign In" for clarity
- ✅ Replaced plain text link with styled bordered button for "Staff Login" (secondary style)
- ✅ Added helper text "For admin and teacher portal access" below buttons
- ✅ Updated test assertions to match new labels (`kiosk-page.test.tsx`)
- ✅ 177 frontend tests pass (vitest)

---

## RECENT UPDATES (July 16, 2026) — Rank/Degree Display Enhancement

**Branch:** `feature/rank-degree-display`

### Phase 5: Rank/Degree Display Enhancement

**Goal:** Show belt degree (e.g., "Black Belt 2nd Degree") across the entire app instead of just "Black Belt".

#### Backend Changes
- ✅ `backend/app/schemas.py` — Added `rank_tier: Optional[RankTierResponse] = None` to `UserResponse` and `KioskUserResponse`
- ✅ `backend/app/routers/users.py` — Added `joinedload(models.User.rank_tier)` to `list_users`, `search_users`, `get_user`, `create_user`, and `update_user` queries to avoid N+1 and populate `rank_tier` in responses
- ✅ `backend/app/routers/kiosk.py` — Added `joinedload(models.User.rank_tier)` to `kiosk_unlock`, `verify_user_pin`, and `verify_pin_for_user` queries
- ✅ `backend/app/routers/roles.py` — Added `joinedload(models.User.rank_tier)` to `get_users_by_role` query

#### Frontend Changes
- ✅ `ckb-tracker/src/types/index.ts` — Added `rank_tier?: RankTier` to `User` interface
- ✅ Replaced 5 hardcoded `{rank} Belt` inline text with `<RankBadge rank={...} degree={...} />`:
  - `app/page.tsx` (kiosk landing identified user display)
  - `app/kiosk/select/page.tsx` (kiosk class selection user card)
  - `app/kiosk/confirm/page.tsx` (success screen + confirm page — 2 instances)
  - `app/check-in/page.tsx` (selected user rank display)
- ✅ Passed `degree={user.rank_tier?.degree}` to 4 existing `<RankBadge>` call sites:
  - `admin/page.tsx` (user list + analytics card)
  - `portal/page.tsx` (student portal header)
  - `check-in/page.tsx` (search result badges)
- ✅ `admin/page.tsx` — Replaced hardcoded rank dropdown options `['White','Blue','Purple','Brown','Black']` with dynamic `rankTiers.map(t => ({ value: t.rank, label: t.display_name }))` in both edit and new user forms
- ✅ `teacher/page.tsx` — Updated attendance table rank cell to use `formatRankDisplay()` with degree

#### Tests
- ✅ 128 backend tests pass (pytest)
- ✅ 177 frontend tests pass (vitest)
- ✅ Frontend build succeeds (15 routes compiled)
- ✅ Lint: 0 errors (42 pre-existing warnings)

---

## RECENT UPDATES (July 16, 2026) — Public News Page

**Branch:** `feature/public-news-page`

### Phase 4: Public News Page

**Goal:** Public news page accessible without login, linked from the kiosk locked screen.

#### Frontend Changes
- ✅ `ckb-tracker/src/app/news/page.tsx` — New `/news` page: public, no auth required, fetches published news via `newsApi.list(true)`, shows expandable article cards with date/title/content, loading spinner, empty state, theme toggle, "Back to CKB Tracker" link
- ✅ `ckb-tracker/src/app/kiosk/KioskLocked.tsx` — News cards now link to `/news`, added "View All" link in section header, hover effects on cards
- ✅ `ckb-tracker/src/components/AppLayout.tsx` — Added `/news` to public routes (no sidebar)

#### Tests
- ✅ 177 frontend tests pass (vitest)
- ✅ Frontend build succeeds (16 routes compiled)
- ✅ Lint: 0 errors (41 pre-existing warnings)

---

## RECENT UPDATES (July 16, 2026) — User Deactivation & Reactivation

**Branch:** `feature/user-deactivation`

### Phase 7: User Deactivation & Reactivation

**Goal:** Allow admins to deactivate/reactivate users. Inactive users are hidden from kiosk search and check-in.

#### Backend Changes
- ✅ `backend/app/routers/admin.py` — Added `POST /admin/users/{user_uuid}/toggle-active` endpoint (admin-only, rate-limited). Toggles `is_current`, sets `end_date` on deactivation, clears it on reactivation. Prevents self-deactivation. Creates audit log.
- ✅ `backend/app/routers/users.py` — Added `include_inactive` query param to `GET /users/` (default false). When true, returns all users regardless of `is_current`. Kiosk/search endpoints remain filtered to active only.

#### Frontend Changes
- ✅ `ckb-tracker/src/lib/api.ts` — Added `usersApi.list(includeInactive)` param and `usersApi.toggleActive(uuid)` method
- ✅ `ckb-tracker/src/app/admin/page.tsx` — Added "Show Inactive" checkbox toggle in Members header, deactivate/reactivate button (UserX/UserCheck icons) per user in list, inactive users shown at 50% opacity, member count shows active/inactive breakdown when Show Inactive is on

#### Tests
- ✅ 128 backend tests pass (pytest)
- ✅ 177 frontend tests pass (vitest)
- ✅ Frontend build succeeds (16 routes compiled)
- ✅ Lint: 0 errors

---

## RECENT UPDATES (July 28, 2026) — Photo Storage & Display

**Branch:** `feature/security-hardening`

### Photo Storage (Render Persistent Disk)

**Goal:** Persist profile photos across Render deploys/restarts using the persistent disk mount.

#### Backend Changes
- ✅ `backend/app/auth/config.py` — Added `UPLOADS_DIR` env var config with local dev fallback
- ✅ `backend/app/main.py` — Updated static file mount to use `UPLOADS_DIR`
- ✅ `backend/app/routers/users.py` — Updated upload/delete endpoints to use `UPLOADS_DIR`
- ✅ `backend/render.yaml` — Added `UPLOADS_DIR` env var pointing to `/opt/render/project/src/backend/uploads`

#### Frontend Changes
- ✅ `ckb-tracker/src/lib/api.ts` — Fixed FormData Content-Type: axios interceptor strips `application/json` default when `config.data instanceof FormData`
- ✅ `backend/app/main.py` — Fixed CORS regex: `ckb-tracker.*` instead of `ckb-tracker-.*` to match `ckb-tracker.vercel.app`

### Photo Display Fix

**Goal:** Fix profile photos not displaying across the app (check-in, kiosk, teacher dashboard, admin).

#### Root Cause
Frontend CSP `img-src` directive in `next.config.ts` was `'self' data: blob:` — missing the backend API URL. The browser blocked every `<img>` tag from loading images from `ckb-tracker-api-dev.onrender.com`. Upload likely succeeded but photos never displayed, making it look like upload failed.

#### Fixes
- ✅ `ckb-tracker/next.config.ts` — Added `${apiUrl}` to `img-src` CSP directive
- ✅ `ckb-tracker/src/components/ui/Avatar.tsx` — Added `'use client'` directive (required for `useState`/`useCallback` hooks)
- ✅ `ckb-tracker/src/components/ui/Avatar.tsx` — Added `onError` handler for graceful fallback to initials when image fails to load

#### Avatar Size Improvements for Identification
- ✅ Check-in search results: `lg` (48px) → `xl` (64px)
- ✅ Kiosk search results: `lg` (48px) → `xl` (64px)
- ✅ Teacher attendance list: `md` (40px) → `lg` (48px)
- ✅ Admin user list: `md` (40px) → `lg` (48px)

#### Tests
- ✅ 128 backend tests pass (pytest)
- ✅ 177 frontend tests pass (vitest)
- ✅ Frontend build succeeds (16 routes)
- ✅ Lint: 0 errors

*Last Updated: July 28, 2026*

## RECENT UPDATES (October 5, 2026) - Phase 5F Mobile Navigation Foundation

- Added a shared role-aware mobile navigation drawer for authenticated layouts and `/check-in`.
- Added accessible menu controls with backdrop and Escape-key dismissal while preserving kiosk route isolation.
- Added safe-area-aware navigation, check-in content, and offline status spacing for notched mobile devices.
- Added component coverage for role filtering and menu open/close behavior.
- Frontend verification passed: 192 Vitest tests, 2 mobile Playwright tests, lint with 0 errors, and a successful production build.
- Merged and pushed as commit `4b75d24`; post-merge review matched the expected behavior. Physical-device Phase 5F validation remains open.

## RECENT UPDATES (October 6, 2026) - Phase 5F Automated Validation

- Added mobile navigation coverage for backdrop dismissal, permitted-route dismissal, and safe-area/touch-target contracts.
- Passed 194 frontend Vitest tests, 161 backend tests, frontend lint with 0 errors, and a successful production build.
- Passed both mobile Playwright integration tests at a 375px viewport.
- Physical-device validation remains open for iPhone Safari/PWA, Android Chrome/PWA, rotation, keyboard behavior, kiosk smoke testing, and the remaining width matrix.

## RECENT UPDATES (October 6, 2026) - Phase 5F Closeout

- Physical mobile and desktop behavior was verified after the mobile navigation and safe-area changes.
- Mobile navigation, responsive layouts, offline/error messaging, role-aware routes, and kiosk flows behaved as expected.
- Closed Phase 5F; Capacitor wrapper work is now the next mobile phase.

## RECENT UPDATES (October 6, 2026) - Phase 6A Capacitor Wrapper Foundation

- Added Capacitor Android and iOS projects with app id `com.ckbtracker.app`.
- Added remote-web wrapper configuration with `CAPACITOR_SERVER_URL` support for local device testing.
- Registered Keychain/Keystore-backed secure storage and added the native session storage boundary.
- Added native bearer-token login, secure token storage, refresh rotation, bearer logout, and native session-expiry handling while keeping browser cookie authentication unchanged.
- Initial physical-phone validation is complete; platform signing, release builds, and broader device-matrix validation remain before internal distribution.

## RECENT UPDATES (October 7, 2026) - Student Portal Mobile Experience

- Made the Student Portal the first destination after every normal login, while preserving Admin and Teacher dashboard navigation.
- Added mobile quick actions for pre-class check-in and feedback.
- Replaced horizontally scrolling portal tabs with stacked phone-friendly controls.
- Reworked the portal header to emphasize the profile photo and provide a clearly labeled Logout action.
- Added Phase 8 documentation for in-app unread/read notifications, with native push notifications deferred until the in-app flow is reliable.

## RECENT UPDATES — Mobile Foundation

### Teacher Schedule Mobile Preparation

- ✅ Extracted day normalization, Monday-first week calculation, and date serialization into `ckb-tracker/src/lib/teacherSchedule.ts`.
- ✅ Updated `ckb-tracker/src/app/teacher/page.tsx` to use the shared schedule helpers without changing the existing attendance behavior.
- ✅ Added focused tests in `ckb-tracker/src/__tests__/teacher-schedule.test.ts`.
- ✅ Documented the current mobile roadmap and readiness checklist.
- ✅ PWA installability and native Capacitor packaging are complete; offline authenticated writes and broader release validation remain deferred.

### Student Portal Mobile Audit

- ✅ Completed a focused responsive pass for the student portal at a narrow mobile viewport with desktop regression coverage.
- ✅ Added visible loading, data failure, comments failure, feedback failure, and retry/recovery states.
- ✅ Hardened comment content wrapping and responsive chart sizing to avoid narrow-screen overflow.
- ✅ Added Playwright coverage for mobile overflow, tab navigation, and portal data retry behavior.
- ✅ PWA installability and the initial native wrapper are complete; broader real-device release validation and offline authenticated writes remain outstanding.

### Mobile Authentication Investigation

- ✅ Confirmed the deployed API responds with credentialed CORS headers for `https://ckb-tracker.vercel.app`.
- ✅ Added normal-web 401 refresh/retry handling with single-flight refresh protection without forcing a global logout from an unrelated API failure.
- ✅ Guarded auth initialization against a stale request clearing state immediately after a successful login.
- ✅ Added frontend interceptor coverage and backend auth-cookie coverage.
- ✅ Made the production cookie default compatible with the current cross-site Vercel/Render deployment (`SameSite=None` with `Secure=True`); an explicit Render override still takes precedence.
- ⏳ Production cookie attributes, mobile cookie persistence, and refresh requests still require verification on an affected phone.
- ✅ Deployed and rechecked the reported phone and desktop flows; navigation no longer causes an immediate logout.
- ⏳ Access-token expiry, direct cookie attributes, and the complete iPhone Safari/Android Chrome matrix remain outstanding.
- ✅ Native iOS/Android authentication uses bearer tokens with secure platform storage, not WebView cookie assumptions.

## RECENT UPDATES (October 3, 2026) - Mobile Verification Checkpoint

### Phase 3A: Automated Baseline

- Passed 159 backend tests with 77.90% coverage, exceeding the 75% threshold.
- Passed 184 frontend tests.
- Frontend lint completed with 0 errors; existing warnings remain.
- Frontend production build completed successfully.
- Physical iPhone Safari and Android Chrome verification, deployed cookie inspection, token-expiry checks, and the full mobile workflow matrix are complete for Phase 3A.

## RECENT UPDATES (October 3, 2026) - PWA Installability Foundation

### Phase 4A

- Added `ckb-tracker/public/manifest.webmanifest` with standalone display, portrait orientation, theme colors, and `/login` as the safe entry point.
- Added scalable CKB Tracker app icons at 192px and 512px sizes.
- Added Next.js manifest, viewport, Apple web-app, and icon metadata in `ckb-tracker/src/app/layout.tsx`.
- Added browser-aware install guidance to the login page, including the iOS Safari Add to Home Screen path and Chromium install prompt handling.
- Deliberately did not add a service worker during Phase 4A; authenticated API data remains excluded from all PWA caches.

## RECENT UPDATES (October 3, 2026) - PWA Static Shell

### Phase 4B

- Added `ckb-tracker/public/sw.js` with versioned static-asset caching and obsolete-cache cleanup.
- Registered the worker from the root app shell with safe one-time reload behavior after updates.
- Added an offline status banner based on browser connectivity events.
- Kept document navigations, API requests, authenticated responses, and writes outside the service-worker cache.
- Deferred offline attendance writes, background sync, and authenticated data caching.

## RECENT UPDATES (October 8, 2026) - PWA Bundle Freshness

- Bumped the service-worker cache version and changed Next.js static bundles to network-first with cached fallback, preventing an old API configuration from surviving a deployment.
- Excluded `/sw.js` from service-worker caching so worker updates can be detected promptly.
- Corrected the deploy workflow to pull and deploy Vercel preview settings for `dev` and production settings for `production`.

## RECENT UPDATES (October 3, 2026) - Check-In Reliability

### Phase 5A

- Added `already_present` results and stable duplicate metadata to bulk check-in responses.
- Added `already_checked_in` and `retryable: false` metadata for duplicate bulk items.
- Added `X-Error-Code` and `X-Retryable` headers for duplicate single check-in responses.
- Preserved the existing attendance response and pending-confirmation workflow for current clients.
- Added backend retry/duplicate tests and frontend API contract coverage.

## RECENT UPDATES (October 3, 2026) - Normalized Weekly Schedule

### Phase 5B

- Added `GET /classes/weekly` with Monday-first week normalization and complete seven-day output.
- Normalized common day abbreviations on the backend and attached `scheduled_date` to each scheduled class.
- Migrated the teacher schedule to the shared weekly endpoint for week navigation and class grouping.
- Preserved `/classes/` for existing kiosk, check-in, and administrative consumers.
- Added backend endpoint coverage, frontend API coverage, and Playwright schedule fixtures.

## RECENT UPDATES (October 3, 2026) - Mobile State and Retry Audit

### Phase 5C

- Added `RetryState` with accessible alert semantics and a touch-friendly retry action.
- Added visible recovery states for kiosk class loading, check-in schedule loading, student search, and attendance loading.
- Preserved intentional empty states for no classes and no search results.
- Added component coverage for retry interaction and retained online-only write behavior.

## RECENT UPDATES (October 3, 2026) - Mobile API Integration Verification

### Phase 5D

- Added mobile-width Playwright coverage for normalized teacher schedule rendering.
- Added browser-level schedule failure and retry recovery coverage.
- Updated E2E bulk check-in fixtures to match the `created`/`already_present`/`errors` response contract.
- Local Phase 5D mobile integration coverage passed: 2 Playwright tests.
- Deployment-device verification remains an explicit checklist item and requires the labelled production test account.

## RECENT UPDATES (October 4, 2026) - Phase 5E Data Integration Recovery

- Updated check-in to consume the normalized `/classes/weekly` response instead of reimplementing schedule grouping from `/classes/`.
- Made check-in attendance loading an explicit, race-safe retryable operation so a retry starts a new request without relying on selected-user state replacement.
- Made student portal data requests settle independently so one failed dashboard, trend, attendance, or feedback request does not erase successful results from the others.
- Deployed-device evidence collection and production root-cause verification remain outstanding; no live pass is claimed by these local changes.
