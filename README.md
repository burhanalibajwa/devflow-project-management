# DevFlow — Collaborative Project Management Platform

DevFlow is a Jira/Trello/Linear-style project management SaaS: organizations,
teams, projects, a drag-and-drop Kanban board, comments, attachments,
notifications, activity logs, sprints, and reporting — built on Django REST
Framework + Channels and a React + Vite frontend, backed by PostgreSQL and
Redis.

> **Status: All 12 phases complete.** This README documents the full
> build. See [Build Phases](#build-phases) below for what shipped in each
> one.

## Technology Stack

**Backend:** Python 3.12, Django 5, Django REST Framework, SimpleJWT,
Django Channels (WebSockets), Celery + Redis, PostgreSQL, drf-spectacular
(OpenAPI docs), Pillow, django-filter.

**Frontend:** React 18, Vite, Tailwind CSS, React Router, Axios, TanStack
Query, Zustand, React Hook Form, @hello-pangea/dnd (Kanban drag-and-drop),
Recharts, lucide-react icons.

**Infra:** Docker, Docker Compose, PostgreSQL, Redis.

## Architecture

```
devflow/
├── backend/
│   ├── manage.py
│   ├── config/               # settings (base/development/production), urls, asgi, wsgi, celery
│   ├── apps/
│   │   ├── accounts/         # custom User model, auth, JWT
│   │   ├── organizations/    # Organization, OrganizationMember
│   │   ├── teams/            # Team, TeamMember
│   │   ├── projects/         # Project, ProjectMember
│   │   ├── tasks/            # Task, TaskLabel, Sprint, Kanban ordering
│   │   ├── comments/         # Comment, @mentions
│   │   ├── attachments/      # Attachment upload/download
│   │   ├── notifications/    # Notification model + WebSocket consumer
│   │   ├── activity/         # ActivityLog (audit trail)
│   │   └── dashboard/        # stats, reports, global search
│   ├── requirements.txt
│   ├── Dockerfile            # development image (Daphne, bind-mount friendly)
│   ├── Dockerfile.prod       # production image (multi-stage, non-root, healthcheck)
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/  pages/  layouts/  hooks/  services/  store/  utils/  assets/
│   ├── package.json
│   ├── Dockerfile            # development image (Vite dev server)
│   ├── Dockerfile.prod       # production image (static build served by nginx)
│   ├── nginx.conf
│   └── .env.example
├── docker-compose.yml        # development stack
├── docker-compose.prod.yml   # production stack
├── .env.example               # compose-level vars (POSTGRES_*, VITE_* build args)
└── README.md
```

Each Django app is self-contained (models, serializers, views, urls,
permissions). The frontend talks to the backend exclusively through the
REST API (`/api/...`) and a WebSocket endpoint (`/ws/notifications/`) for
real-time notifications.

## Entity Relationship Overview

```
User ──< OrganizationMember >── Organization
Organization ──< Team ──< TeamMember >── User
Organization ──< Project >── Team
Project ──< ProjectMember >── User
Project ──< Task >── User (assignee, reporter)
Task ──< Comment >── User
Task ──< Attachment
Task ──< TaskLabel (M2M)
Project ──< Sprint ──< Task
User ──< Notification
Organization/Project/Task ──< ActivityLog
```

## API Overview

All endpoints are namespaced under `/api/`. Interactive docs (Swagger UI)
are served at `/api/docs/` once the backend is running; the raw OpenAPI
schema is at `/api/schema/`.

```
/api/auth/register/             POST
/api/auth/login/                POST
/api/auth/refresh/              POST
/api/auth/logout/               POST
/api/auth/me/                   GET, PATCH
/api/auth/password/change/      POST
/api/auth/password/forgot/      POST
/api/auth/password/reset/       POST

/api/organizations/                      GET, POST
/api/organizations/{id}/                 GET, PATCH, DELETE
/api/organizations/{id}/members/         GET, POST
/api/organizations/{id}/members/{mid}/   PATCH, DELETE

/api/teams/                              GET, POST  (filter: ?organization=)
/api/teams/{id}/                         GET, PATCH, DELETE
/api/teams/{id}/members/                 GET, POST
/api/teams/{id}/members/{mid}/           DELETE

/api/projects/                           GET, POST  (filter: ?organization=&team=&status=&priority=, search=, ordering=)
/api/projects/{id}/                      GET, PATCH, DELETE
/api/projects/{id}/members/              GET, POST
/api/projects/{id}/members/{mid}/        DELETE

/api/tasks/                              GET, POST  (filter: ?project=&status=&priority=&assignee=&labels=&sprint=&organization=&due_before=&due_after=, search=, ordering=)
/api/tasks/{id}/                         GET, PATCH, DELETE
/api/tasks/{id}/reorder/                 POST  (drag-and-drop: {"status": "...", "position": N})
/api/labels/                             GET, POST  (filter: ?organization=)
/api/labels/{id}/                        DELETE
/api/sprints/                            GET, POST  (filter: ?project=&status=)
/api/sprints/{id}/                       GET, PATCH, DELETE

/api/tasks/{id}/comments/                GET, POST
/api/comments/{id}/                      PATCH, DELETE

/api/tasks/{id}/attachments/             GET, POST  (multipart)
/api/attachments/{id}/                   DELETE

/api/activity/                           GET  (filter: ?organization=&project=&task=)

/api/notifications/                       GET  (filter: ?is_read=true|false)
/api/notifications/unread-count/          GET
/api/notifications/mark-all-read/         POST
/api/notifications/{id}/read/             POST

ws://.../ws/notifications/?token=<access_token>  — real-time push (see below)

/api/dashboard/                          GET  (?organization=&project= — stats + chart data)

/api/reports/task-completion/            GET  (?project=&team=&user=&start_date=&end_date=)
/api/reports/project-progress/           GET  (?organization=&team=)
/api/reports/team-productivity/          GET  (?project=&team=&user=&start_date=&end_date=)
/api/reports/overdue-tasks/              GET  (?project=&team=&user=)
/api/reports/priority-distribution/      GET  (?project=&team=&user=&start_date=&end_date=)
/api/reports/status-distribution/        GET  (?project=&team=&user=&start_date=&end_date=)

/api/search/                             GET  (?q=&organization= — projects, tasks, teams, users)
```

## Role-Based Access Control

Organization membership carries one of five roles (`apps/organizations/models.py::OrganizationMember.Role`),
enforced **server-side** in every app's views via `apps/organizations/permissions.py`:

| Role | Can |
|---|---|
| `OWNER` | Everything below, plus delete the organization; only one per org (the creator); cannot be removed or have their role changed |
| `ADMIN` | Manage org settings/members/teams, create projects |
| `PROJECT_MANAGER` | Create projects; manage projects they're assigned to manage |
| `MEMBER` | View + participate (join teams/projects when added); default role |
| `VIEWER` | Read-only |

Team leaders and assigned project managers additionally get manage rights
over *their specific* team/project even without an org-wide Owner/Admin role.
A user must already be an organization member before they can be added to
one of its teams or projects. For tasks: any non-Viewer organization member
can create/edit tasks and drag them across the Kanban board; deleting a
task requires Owner/Admin/Project-Manager or the project's assigned manager.
Comments follow the same non-Viewer rule to create, author-only to edit,
and author-or-Owner/Admin to delete. Attachments: any non-Viewer member can
upload (subject to file-type and size limits below); the uploader, the
project's manager, or Owner/Admin can delete.

## File Upload Limits

Attachments are validated both client- and server-side:
- **Allowed types:** `.png .jpg .jpeg .pdf .doc .docx .xls .xlsx .zip` (see `ALLOWED_ATTACHMENT_EXTENSIONS` in `backend/config/settings/base.py`)
- **Max size:** 15MB by default, configurable via `MAX_UPLOAD_SIZE_MB` in `.env`
- Executable and other dangerous file types are rejected outright — the extension allowlist is enforced at the model (`validators=`) and serializer level, not just in the UI.

## Notifications & Real-Time Updates

Every notification is written to Postgres first (source of truth), then
pushed live over a per-user WebSocket group if a channel layer is reachable
— a Redis hiccup degrades to DB-only rather than failing the request that
triggered it (`apps/notifications/services.py::notify`).

**Triggers:** task assigned (on create or reassignment), task status
changed (both manual edits and Kanban drag-and-drop), @mentioned in a
comment, someone comments on a task you're assigned to or reported, added
to a team, added to a project, and a task deadline approaching (daily
Celery Beat job, `apps/notifications/tasks.py::check_upcoming_deadlines`,
08:00 UTC). A user is never notified about their own action.

**Connecting:** `ws://localhost:8000/ws/notifications/?token=<access_token>`
using the same JWT access token issued at login — authenticated via
`apps/notifications/middleware.py::JWTAuthMiddleware`. Requires the ASGI
server (Daphne) or the Docker Compose setup; `manage.py runserver` alone
does not serve WebSockets.

## Dashboard, Calendar, Sprints & Reports

- **Dashboard** (`GET /api/dashboard/`): summary counts, tasks-by-status
  and tasks-by-priority breakdowns (pie/bar charts on the frontend via
  Recharts), per-project progress bars, a team productivity leaderboard,
  and recent activity/notifications — all scoped to organizations the
  requesting user belongs to.
- **Calendar**: no dedicated backend endpoint — the frontend calendar page
  reuses `GET /api/tasks/?organization=&due_after=&due_before=` (the
  `organization` filter alias was added in Phase 9 specifically for this)
  to render a month grid of task deadlines.
- **Sprints** (`apps/tasks/models.py::Sprint`): belong to a project, have
  `PLANNED`/`ACTIVE`/`COMPLETED` status, and tasks optionally link to one
  via `Task.sprint`. Creating/editing a sprint uses the same permission
  rule as managing a project (project manager or org owner/admin).
- **Reports** (`/api/reports/...`): six read-only endpoints — task
  completion, project progress, team productivity, overdue tasks, and
  priority/status distribution — each filterable by `project`, `team`,
  `user`, and `start_date`/`end_date` where relevant.

## Search, Theme & Responsive Design

- **Global search** (`GET /api/search/?q=&organization=`): searches
  projects, tasks, teams, and users in one call, always scoped to
  organizations the requesting user belongs to — never usable to enumerate
  data outside your own workspaces. Frontend: `GlobalSearchBar` in the app
  header, 300ms debounced, dropdown grouped by category.
- **Theme**: Light / Dark / System, set in Profile → Appearance. Persisted
  to `localStorage`, applied synchronously in `main.jsx` before React
  mounts (no flash of the wrong theme), and stays in sync with OS-level
  theme changes when "System" is selected.
- **Responsive**: sidebar collapses to a drawer under the `md` breakpoint
  (`AppLayout`), the Kanban board scrolls horizontally on narrow screens
  instead of squeezing columns, and modals cap at `90vh` with internal
  scroll so they never overflow a small viewport.

## Requirements

- Docker + Docker Compose (recommended path), **or**
- Python 3.12+, Node.js 20+, PostgreSQL 16, Redis 7 (running everything locally)

## Environment Variables

Copy the example files and fill in real values before running anything:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Never commit `backend/.env` or `frontend/.env` — they're already in
`.gitignore`. See `backend/.env.example` for the full variable list
(database credentials, `SECRET_KEY`, `JWT_SECRET_KEY`, Redis URL, CORS
origins, email settings).

## Running with Docker (recommended for development)

```bash
cp .env.example .env                     # compose-level vars (POSTGRES_*)
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
# edit backend/.env: set a real SECRET_KEY, JWT_SECRET_KEY, POSTGRES_PASSWORD
# keep POSTGRES_PASSWORD in sync between .env and backend/.env

docker compose up --build
```

This starts: `db` (PostgreSQL), `redis`, `backend` (Daphne ASGI server,
runs migrations + collectstatic on boot), `celery_worker`, `celery_beat`,
and `frontend` (Vite dev server). Source directories are bind-mounted for
hot reload — this is the **development** compose file.

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/
- API docs: http://localhost:8000/api/docs/
- Django admin: http://localhost:8000/admin/

## Running with Docker (production)

```bash
cp .env.example .env
# edit .env: set VITE_API_BASE_URL / VITE_WS_BASE_URL to your real public
# domain (Vite bakes these into the static build — see frontend/Dockerfile.prod)
cp backend/.env.example backend/.env
# edit backend/.env: DEBUG=False, real SECRET_KEY, real JWT_SECRET_KEY,
# real POSTGRES_PASSWORD, EMAIL_* if you want real password-reset emails

docker compose -f docker-compose.prod.yml up --build -d
```

Differences from the dev compose file: no source bind mounts (code is
baked into the image), the frontend is a static build served by nginx
(`frontend/Dockerfile.prod` + `frontend/nginx.conf`) instead of the Vite
dev server, the backend image runs as a non-root user with a multi-stage
build (`backend/Dockerfile.prod`), every service has a `HEALTHCHECK`, and
`config/settings/production.py` refuses to boot if `SECRET_KEY`/
`JWT_SECRET_KEY` are still their insecure development defaults.

- Frontend: http://localhost/
- Backend API: http://localhost:8000/api/

For a real deployment, put this behind a reverse proxy/load balancer with
TLS termination (the app itself expects `SECURE_SSL_REDIRECT=True` in
production, so it assumes something upstream is terminating HTTPS).

## Running Locally (without Docker)

### Database setup

```bash
# create a PostgreSQL database + user matching backend/.env
createdb devflow
createuser devflow_user --pwprompt
```

### Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # then edit with real local values
python manage.py makemigrations accounts organizations teams projects tasks comments attachments activity notifications
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data     # optional: dev org/teams/projects/tasks/comments, see below
python manage.py runserver
```

For WebSockets locally, run Daphne instead of `runserver`:

```bash
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

Celery (in separate terminals, Redis must be running):

```bash
celery -A config worker -l info
celery -A config beat -l info
```

### Frontend setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Testing

```bash
# backend — 100+ tests across every app (accounts, organizations, teams,
# projects, tasks, comments, attachments, activity, notifications, dashboard)
cd backend
python manage.py test

# frontend — unit/component tests (vitest + Testing Library)
cd frontend
npm test

# frontend lint
npm run lint
```

Backend coverage: authentication flows, role-based permission boundaries
for every app, Kanban drag-and-drop position math (same-column and
cross-column moves), file upload validation, @mention parsing, activity
log side-effects, notification triggers and self-notify suppression,
dashboard/report aggregation correctness, and search scoping.

Frontend coverage is intentionally lighter (per spec: "where practical") —
`FormInput`, `ProtectedRoute` (redirect + pass-through), and a `LoginPage`
smoke test. Neither backend nor frontend test suites have been executed in
the environment that generated this code (no network access to install
Django/npm packages) — run the commands above in your own environment
before trusting a green build.

## Seed Data

```bash
python manage.py seed_data
```

Creates 5 development-only user accounts, one organization ("DevFlow
Technologies"), 4 teams (Development, Design, Marketing, QA), 3 projects
(E-Commerce Platform, Mobile Application, Company Website), 4 task labels,
5 realistic tasks, a couple of sample comments (with an @mention), and a
few activity log entries. Notification rows aren't seeded directly, but
running the app normally (assigning tasks, commenting) generates them via
the same code paths described above.
The command is idempotent — safe to re-run, it skips anything that
already exists.

| Name | Username | Email | Org role |
|---|---|---|---|
| Ali Raza | `ali` | ali@devflow.local | Owner (superuser) |
| Ahmed Khan | `ahmed` | ahmed@devflow.local | Admin |
| Sara Malik | `sara` | sara@devflow.local | Project Manager |
| Zainab Iqbal | `zainab` | zainab@devflow.local | Member |
| Bilal Hassan | `bilal` | bilal@devflow.local | Member |

## Default Development Credentials

All seeded accounts above share the password `DevFlow123!`.

**This is a development-only password, clearly documented here on purpose.
Never reuse it, and never run `seed_data` against a deployed/production
database.**

## Security

- **Auth:** JWT access/refresh via SimpleJWT, refresh-token blacklisting on
  logout, password hashing via Django's default (PBKDF2), password reset
  tokens are single-use and expire after 1 hour.
- **Rate limiting:** DRF scoped throttling — `10/min` on register/login/
  forgot-password/reset-password specifically, plus a general `300/min`
  per authenticated user and `30/min` per anonymous IP on everything else
  (`REST_FRAMEWORK.DEFAULT_THROTTLE_RATES` in `config/settings/base.py`).
- **Authorization:** every write endpoint checks organization role
  server-side (see [Role-Based Access Control](#role-based-access-control))
  — the frontend hides buttons the user can't use, but the API enforces it
  independently, so a direct API call without the right role still 403s.
- **File uploads:** extension allowlist + size cap enforced at the model
  and serializer level, not just the UI (see
  [File Upload Limits](#file-upload-limits)).
- **Error handling:** `apps/accounts/exceptions.py::custom_exception_handler`
  logs unhandled exceptions server-side and returns a generic message to
  the client — no stack traces or internal details ever reach the browser,
  in `DEBUG=True` or `False`. The frontend's `ErrorBoundary` component
  catches unexpected render errors the same way, client-side.
- **Production settings** (`config/settings/production.py`): forces
  `DEBUG=False`, HTTPS redirect, secure cookies, HSTS (1 year, includes
  subdomains, preload), `X-Frame-Options: DENY`, `X-Content-Type-Options:
  nosniff`.
- **CORS:** locked to `CORS_ALLOWED_ORIGINS` from `.env` — never wildcarded.
- **Secrets:** `SECRET_KEY`, `JWT_SECRET_KEY`, DB credentials, and Redis URL
  all come from environment variables; nothing is hardcoded, and `.env` is
  gitignored.

## API Documentation

Interactive Swagger UI: `http://localhost:8000/api/docs/` (once the
backend is running). Raw OpenAPI 3 schema: `http://localhost:8000/api/schema/`.
Generated automatically from the DRF serializers and views by
drf-spectacular — no endpoint is documented by hand, so the docs can't
drift out of sync with the actual API contract.

## Troubleshooting

- **`django.db.utils.OperationalError: could not connect to server`** —
  Postgres isn't up yet or `DATABASE_URL`/`POSTGRES_*` in `.env` don't match
  `docker-compose.yml`. With Docker, `depends_on` + healthchecks handle
  ordering; locally, start Postgres first.
- **CORS errors in the browser console** — confirm `CORS_ALLOWED_ORIGINS`
  in `backend/.env` includes your frontend's exact origin (scheme + host +
  port).
- **401 loops / constant logout** — check that `VITE_API_BASE_URL` points
  at the running backend and that `JWT_SECRET_KEY` hasn't changed between
  issuing and validating a token.
- **WebSocket connection refused** — WebSockets require the ASGI server
  (Daphne), not `manage.py runserver`. Use `daphne ... config.asgi:application`
  or the Docker Compose setup.
- **429 Too Many Requests** — you've hit a DRF throttle limit (see
  [Security](#security)). Expected behavior under load testing or rapid
  manual retries; wait out the window or adjust
  `DEFAULT_THROTTLE_RATES` for local development.
- **`npm test` fails to find vitest** — run `npm install` first; `vitest`
  and Testing Library are devDependencies, not globally installed.

## Future Improvements

- Google/GitHub OAuth login alongside email+password
- Recurring/template tasks
- Per-organization custom task statuses (beyond the fixed 4-column Kanban)
- Bulk task operations (multi-select, bulk-assign, bulk-move)
- Sprint velocity charts once enough historical sprint data exists
- Exportable reports (CSV/PDF)

## Build Phases

- [x] Phase 1 — Project structure, Docker, environment config
- [x] Phase 2 — Custom user model, JWT auth, profile
- [x] Phase 3 — Organizations, teams
- [x] Phase 4 — Projects
- [x] Phase 5 — Tasks, labels, priorities
- [x] Phase 6 — Kanban board + drag-and-drop
- [x] Phase 7 — Comments, attachments, activity log
- [x] Phase 8 — Notifications + WebSockets
- [x] Phase 9 — Calendar, sprints, reports, dashboard charts
- [x] **Phase 10 — Search, filters, dark/light mode, responsive polish** (this commit)
- [x] **Phase 11 — Testing, error handling, security hardening, API docs** (this commit)
- [x] **Phase 12 — Docker finalization, production settings, cleanup** (this commit)
