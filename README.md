# ielts_portal

PTE + IELTS practice portal — Django 5.2, Django Templates, Tailwind CSS, Alpine.js, Motion One.

## Quick start: set up and run

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv run python scripts/setup_demo_data.py   # database, questions, stored media, demo logins
uv run python manage.py runserver
```

Open http://127.0.0.1:8000/accounts/login/ and use a demo account:

| user | password | role |
|------|----------|------|
| `admin` | `admin12345` | **Admin**: all clients (`/manage/`), site admin (`/admin/`) |
| `teacher` | `teacher12345` | **Client**: Kathmandu Demo Institute (`/client/`) |
| `anjali` | `anjali12345` | **Student** of that client, with three weeks of history |
| `learner` | `learner12345` | **Student** of that client (PTE), no history |
| `student` | `student12345` | **Student** from the website (default client) |

These logins are for local use only. No API keys are needed. Guide to the main features,
scoring rules and production setup: [`docs/GUIDE.md`](docs/GUIDE.md).

- Product & engineering playbook: [`docs/playbook/`](docs/playbook/00-README.md)
- Phase-wise progress: [`docs/TRACKER.md`](docs/TRACKER.md)
- Auth design (Google via Firebase): [`docs/playbook/07-authentication-firebase.md`](docs/playbook/07-authentication-firebase.md)

## Layout

| Path | Purpose |
|------|---------|
| `config/` | Project package; settings split into `settings/base.py`, `dev.py` (default for `manage.py`), `prod.py` (default for WSGI/ASGI) |
| `pages/` | Public pages (landing, about, contact) |
| `core/` | Shared base models (`TimeStampedModel`), context processors, `/api/health/`, `manage.py tailwind` |
| `accounts/` | Custom `User` + `UserProfile` |
| `tenancy/` | Clients (`Tenant`), `Membership`, `AccessInvite`; one default client for website sign-ups |
| `catalog/` | `Exam`, `QuestionType`, `Question`, `Asset`, `Tag`, `MockPack`, `MockPackItem`, `StudyAid` |
| `attempts/` | `Attempt`, `AttemptItem`, `FeedbackNote` |
| `scoring/` | `ScoreBreakdown`, `ScoringConfig` |
| `plans/` | `Plan`, `PlanDay`, `PlanEnrolment`, `PlanDayProgress`, `Entitlement` |
| `analytics/` | Student dashboard, skills, levels, stages, daily tasks, insights |
| `clients/` | Client dashboard (`/client/`), mock builder, assignments, practice rules; admin area (`/manage/`) |
| `templates/` | All templates (`base.html`, `components/`, `<app>/…`) |
| `static/src/tailwind.css` | Tailwind source → built to `static/css/app.css` |
| `static/js/api.js` | Central browser API client (`window.api`) — use it for every JSON call |
| `static/vendor/` | Vendored Alpine.js and Motion One |

## Setup from scratch (empty database)

Uses SQLite (`db.sqlite3`) locally.

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Open http://127.0.0.1:8000/ (admin at `/admin/`). Settings read `DJANGO_*` env vars (see `.env.example`).

## Test server

```bash
# With Docker (web + PostgreSQL), http://localhost:8000
echo "DJANGO_SECRET_KEY=$(openssl rand -hex 32)" >> .env
docker compose up --build

# Without Docker
uv sync --extra postgres --extra server --no-dev
uv run python scripts/start_server.py
```

The second way needs the variables in [`docs/GUIDE.md`](docs/GUIDE.md#test-and-production-servers).

## Tailwind

`static/css/app.css` is committed, so `runserver` works without a build. After changing templates/classes:

```bash
uv run python manage.py tailwind          # one-off minified build
uv run python manage.py tailwind --watch  # rebuild on change while developing
```

The first run downloads the pinned standalone Tailwind CLI (no Node needed).

## Question bank

`uv run python manage.py populate` loads original IELTS and PTE practice content with its
stored audio and images. Safe to re-run: timings and questions edited in the admin are kept.
`seed_demo` does the same without printing media warnings. Browse at `/exams/`.

## Sign-in (Google via Firebase)

`/accounts/login/` → **Continue with Google** (Firebase popup) → the ID token is POSTed once to `/api/auth/firebase/`, verified server-side, and swapped for a normal Django session. No passwords; `/admin/` keeps Django password login for superusers. Dev uses the public web config in `config/settings/dev.py`; set `FIREBASE_*` env vars (see `.env.example`) for other projects. Add every host you serve from to Firebase → Authentication → Settings → Authorized domains. Details: [`docs/playbook/07-authentication-firebase.md`](docs/playbook/07-authentication-firebase.md).

## Frontend API client

```js
const health = await api.get("/health/");             // -> /api/health/
await api.post("/attempts/<id>/items/1/save/", { response: {} });
api.setHeader("Authorization", "Bearer <token>");     // future auth
api.onUnauthorized(() => (location.href = "/accounts/login/"));
```

CSRF is attached automatically on unsafe methods; non-2xx responses throw `api.ApiError`.

## Checks

```bash
uv run python manage.py test
uv run python manage.py makemigrations --check --dry-run
uv run ruff check .
uv run ruff format --check .
```

## Practice scoring

Marking is rule-based and instant. See [`docs/GUIDE.md`](docs/GUIDE.md#how-marking-works).
Weights and band tables live in **Scoring → Scoring configs**. Re-mark old attempts with
`manage.py score_attempts --help` or the "Re-score" action in the attempts admin.
