# CKB Tracker Deployment Reference

This document describes the current deployment arrangement. Historical setup notes and credentials have intentionally been removed; secrets belong in Render, Vercel, or GitHub secret stores, never in tracked documentation.

## Current Architecture

| Component | Current service | Status |
|---|---|---|
| Frontend | Vercel project `ckb-tracker` | Live at `https://ckb-tracker.vercel.app` |
| Backend | Render service `ckb-tracker-api-dev` | Live at `https://ckb-tracker-api-dev.onrender.com` |
| Database | Render PostgreSQL `ckb-tracker-db-dev` | Attached to the Render backend |
| Uploads | Render persistent disk | Mounted through `UPLOADS_DIR` |

The repository currently defines one Render-backed environment. A separate production Render service/database is not defined in `backend/render.yaml`. The service name contains `-dev`, but its Render environment is configured as `production` and it serves the current live application.

## Render Configuration

The configuration is in `backend/render.yaml`:

- Build: `cd backend && pip install uv && uv sync`
- Start: `cd backend && uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`
- Python: 3.12
- Database: PostgreSQL 16
- Kiosk idle timeout: `KIOSK_IDLE_MINUTES=240`
- Operational timezone: optional `SITE_TIMEZONE` IANA value; when absent, attendance requests may use the validated browser `X-Client-Timezone` header and then UTC
- Timezone database: Python `tzdata` dependency supplies IANA daylight-saving rules in local and Render environments
- Upload directory: `/opt/render/project/src/backend/uploads`

Secret values are supplied through the Render dashboard. Required categories include the database connection, JWT secret, CORS origins, allowed hosts, SMTP credentials, and upload configuration. The live same-origin Vercel-to-Render browser deployment uses `COOKIE_SECURE=True` and `COOKIE_SAMESITE=Lax`; CSRF protection remains enabled for cookie-authenticated state-changing requests.

After the same-origin proxy deployment, verify the Render environment values before mobile testing. The current web flow has been rechecked on desktop and iPhone: login, `/auth/me`, refresh, protected attendance, teacher, check-in, and admin requests succeed. Keep the deployment record and sanitized route outcomes with the readiness checklist.

The 2026-10-03 mobile verification checkpoint passed the local automated baseline: 159 backend tests with 77.90% coverage, 184 frontend tests, frontend lint with zero errors, and a successful frontend production build. Phase 3A deployed-session and physical-device verification is complete.

## Vercel Configuration

The frontend root directory is `ckb-tracker`. `NEXT_PUBLIC_API_URL` remains the Render API target used by the Vercel rewrite. `NEXT_PUBLIC_API_PROXY=true` is required for Production and Preview; the browser then uses relative API paths while Vercel forwards them to Render. `ckb-tracker/vercel.json` disables native Vercel Git integration because deployment is controlled through GitHub Actions.

The proxy must preserve the original route paths, especially `/auth/refresh`, and must not cache authenticated responses. Admin API rewrites are explicit for `/admin/invites` and `/admin/test-email`; never use a broad `/admin/:path*` rewrite because it hides the frontend `/admin` page. Kiosk routes also require special care: proxy only explicit backend endpoints such as `/kiosk/unlock`, `/kiosk/lock`, and `/kiosk/verify-pin-for-user`; never proxy the frontend pages `/kiosk`, `/kiosk/select`, or `/kiosk/confirm`. Verify `/auth/me`, `/auth/refresh`, attendance, teacher, admin, and kiosk requests after deployment.

Set `NEXT_PUBLIC_SITE_TIMEZONE` when a deployment needs a consistent display timezone. If it is not set, the frontend uses the browser's IANA timezone, while the backend uses `SITE_TIMEZONE`, then `X-Client-Timezone`, then UTC. The planned Admin Site Settings tab will eventually replace environment configuration as the authoritative site-level setting.

## GitHub Actions

### Test workflow

`.github/workflows/test.yml` runs on every push and pull request:

1. Backend Ruff lint and security checks.
2. Frontend ESLint and npm audit (audit is informational).
3. Alembic migration check and SQLite migration run.
4. Backend pytest.
5. Frontend Vitest with coverage.
6. Playwright E2E tests; this job is currently `continue-on-error: true`.

The workflow uses Python 3.12 and Node 22. The frontend package supports Node 20 or newer.

### Deploy workflow

`.github/workflows/deploy.yml` is triggered manually with `workflow_dispatch`. The operator selects `dev` or `production`. After lint and test jobs pass, it:

1. Calls the matching Render deploy hook.
2. Builds and deploys the frontend through the Vercel CLI.

The workflow expects secret names such as `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `RENDER_DEPLOY_HOOK_DEV`, and, when a production service exists, `RENDER_DEPLOY_HOOK_PROD`. Values must only be stored in GitHub Actions secrets/environments.

### Manual Render Database Migration (Phase 6C)

GitHub Actions deploys the application services, but the Phase 6C database migration must be run manually in the Render Shell before the application is restarted against the new code. The current live service is `ckb-tracker-api-dev`; use that service unless the deployment target has been explicitly changed.

#### Before opening the Render Shell

1. Confirm the branch/commit containing migration `d5e6f7a8b9c0` has passed the GitHub test workflow.
2. In Render, create or confirm a PostgreSQL backup for `ckb-tracker-db-dev`. Do not use the Admin UI database reset action.
3. Record the current Render service deploy/version and the current Alembic revision from the shell.
4. Schedule the migration during a low-traffic window. The migration is additive, but application requests should not be tested while the schema is changing.

#### Run the migration

Open **Render → `ckb-tracker-api-dev` → Shell** and run:

```bash
cd /opt/render/project/src/backend
pwd
uv run alembic current
uv run alembic heads
uv run alembic upgrade head
uv run alembic current
```

The final revision must be:

```text
d5e6f7a8b9c0 (head)
```

The Render service supplies `DATABASE_URL`; do not paste, print, or record that value. Do not run `alembic downgrade`, `drop_all`, or any database reset command against the live database.

#### Verify the new schema

Still in the Render Shell, run this read-only verification. It checks the migration revision and the Phase 6C tables without exposing row data:

```bash
uv run python - <<'PY'
import os

from sqlalchemy import create_engine, text

engine = create_engine(os.environ["DATABASE_URL"])
with engine.connect() as connection:
    revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    tables = connection.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_name IN (
                'class_instance_teachers',
                'gym_settings',
                'gym_brandings'
              )
            ORDER BY table_name
            """
        )
    ).scalars().all()

print(f"Alembic revision: {revision}")
print(f"Phase 6C tables: {', '.join(tables)}")
assert revision == "d5e6f7a8b9c0"
assert tables == ["class_instance_teachers", "gym_brandings", "gym_settings"]
PY
```

If any command fails, stop and preserve the error output for the next session. Do not repeatedly rerun a partially completed migration and do not manually edit `alembic_version`.

#### Restart and smoke-test

After the schema verification succeeds:

1. Trigger or allow the Render service restart using the new application commit. The start command may run `uv run alembic upgrade head` again; it should report no pending migrations.
2. Confirm `/health` returns successfully.
3. Verify login, active-gym selection, Admin recurring roster management, primary/secondary occurrence assignment, Teacher Dashboard schedule visibility, feedback ownership, branding, and photo/logo upload.
4. Record the Render deploy ID, commit SHA, migration revision, and pass/fail route results in the readiness checklist. Never record credentials, cookies, tokens, PINs, or student data.

The migration is not considered deployed until both the Render revision check and the application smoke tests pass.

## Database Bootstrap

Render startup applies Alembic migrations. Application startup safely initializes rank tiers and backfills missing rank-tier links; it does not seed the full demo dataset.

For a fresh database, run the bootstrap command from `backend/` with administrator-supplied credentials:

```bash
uv run ckb bootstrap --email admin@example.com --password 'Use-a-real-password'
```

The command creates the application roles, the initial admin, and the kiosk service account if they do not already exist. `migrate-and-bootstrap` runs migrations first, then performs the same bootstrap.

## Safe Deployment Procedure

1. Create a feature branch and open a pull request.
2. Wait for the test workflow to complete.
3. Review the changed frontend routes, backend endpoints, migrations, and security configuration.
4. Merge only after the change is approved.
5. Manually migrate the Render database using the Phase 6C procedure above.
6. Manually dispatch the deployment workflow and select the intended environment.
7. Verify `/health`, login/logout, kiosk unlock/lock, student check-in, teacher attendance, and admin access.
8. Record the commit, Render deploy, Vercel deploy, and migration versions.

For timezone changes, verify a check-in near local midnight, a displayed attendance timestamp, and a daylight-saving transition date. Confirm that `SITE_TIMEZONE` and `NEXT_PUBLIC_SITE_TIMEZONE` are either aligned or intentionally left unset for browser fallback.

For the PWA installability phase, verify that `/manifest.webmanifest`, `/icon-192.svg`, and `/icon-512.svg` are served by the deployed frontend and that install guidance appears only in supported browser contexts. No authenticated API responses may be added to a cache.

For PWA Phase 4B, verify `/sw.js` is served with the frontend scope, static assets are available after a reload, API and document requests bypass the worker, and an updated worker removes obsolete `ckb-static-*` caches without leaving stale application data. Test offline messaging separately from server-backed operations.

For Mobile API Phase 5A, verify that repeated check-in submissions return the existing attendance record, preserve the `already_checked_in` code, and never create duplicate attendance rows. Treat the duplicate response as non-retryable while keeping new-network and server errors distinguishable.

For Mobile API Phase 5B, verify `GET /classes/weekly` returns the requested Monday-first week, all seven day buckets, normalized day names, concrete `scheduled_date` values, and stable ordering by time and class name. Confirm the teacher schedule uses this endpoint without changing attendance actions.

For Mobile API Phase 5C, verify kiosk class failures, check-in schedule failures, student search failures, and attendance failures display a visible retry action. Confirm intentional empty results remain distinguishable and that write operations are not automatically repeated.

For Mobile API Phase 5D, run `npm run test:e2e` with the local baseline and then repeat the documented schedule, check-in, duplicate, refresh, logout, and expiry flows against the deployed frontend/API. Record only timestamps, deployment versions, route outcomes, and pass/fail evidence; never record credentials, tokens, PINs, or personal student data. The Phase 5E deployed data and session gate passed on 2026-10-04 for desktop and iPhone.

Because there is no separate staging environment, use a dedicated test account and test data when validating the current live service. Back up the database before authentication, schema, or attendance changes.

## Rollback

- Keep the previous Vercel and Render deployment versions identifiable.
- Disable mobile features with feature flags where available.
- Roll back application code through the hosting provider rather than destructive Git operations.
- Do not destructively roll back an applied database migration; create a corrective migration.
- If a service worker is introduced later, document cache invalidation before release.
- PWA Phase 4A and Phase 4B are limited to installability, static assets, update handling, and network status. Authenticated data caching and offline writes remain prohibited.
