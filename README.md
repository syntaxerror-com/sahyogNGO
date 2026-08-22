# Sahyog — Field Outreach & Health Tracking System

A backend system built for **Human Development Society (HDS)**, an NGO
running an HIV harm-reduction outreach program for injecting drug users
(IDUs) in West Delhi. Replaces paper registers with a small, role-scoped
REST API for tracking client screenings and field service visits, plus
a separate microservice for compliance reporting.

Covers the program's scale: **1,000+ beneficiaries across 11 field
sites**, HIV screening required at least every 6 months per India's
NACP IV guidelines.

## Architecture

```
[Client apps / Postman / future frontend]
              │  (JWT bearer token)
              ▼
   ┌─────────────────────┐
   │   Django REST API    │  ← source of truth: clients, sites,
   │  (sahyog_backend/)    │    screenings, service logs, auth, roles
   │   backed by MySQL      │
   └──────────┬───────────┘
              │  same JWT forwarded
              ▼
   ┌─────────────────────┐
   │  Flask microservice   │  ← aggregates data into compliance
   │  (reports_service/)   │    reports and overdue-screening lists
   └─────────────────────┘
```

Two independent services, on purpose: Django owns all authorization and
data; Flask does no auth of its own; it simply forwards whatever JWT the
caller already has, so a worker's report only ever reflects what they're
already allowed to see.

## Why it's built this way

- **Pseudonymous client IDs, not names.** `Client.pseudonymous_id` (e.g.
  `TI-DEL-0472`) is the only identifier stored — by design, this system
  never holds anyone's real name.
- **Role-based, site-scoped access.** Outreach workers and coordinators
  only see their assigned site's clients; admins see everything. Enforced
  in `core/mixins.py` (`SiteScopedQuerysetMixin`), not just in the UI.
- **Audit logging on client records.** Every read and write against
  `Client` is logged (`audit/models.py`) — who looked at what, and when.
- **Auto-flagged overdue screenings.** `Screening.next_due_date` is
  computed automatically (screening date + 182 days) on save, and
  `GET /api/screenings/due/` surfaces exactly who's overdue right now.
- **MySQL for storage**, with `CONN_MAX_AGE` connection reuse so a
  slow mobile-network request doesn't pay for a fresh DB handshake
  on top of everything else.

## Low-connectivity / offline support

Field workers are often on weak or intermittent mobile signal, so the
API is designed so a phone client can queue work locally and safely
retry:

- **`Screening`** and **`ServiceLog`** each carry a `client_uuid` —
  generated **on the phone** the moment the worker logs the visit or
  screening, not when it's eventually submitted.
- **`POST /api/service-logs/sync/`** and **`POST /api/screenings/sync/`**
  accept a JSON *list* of records in one request, so a worker can log
  several visits offline and push them all at once when they get signal.
- Each record in a sync batch is **idempotent**: if a `client_uuid` the
  server has already seen shows up again (because the app retried a
  request that actually succeeded but timed out on the response), the
  server reports `"already_synced"` instead of creating a duplicate row.
  This is what makes "the connection dropped, just retry the whole
  batch" a safe default for a client app to implement — no special
  dedup logic needed on the phone.
- One bad record in a batch (e.g. references a client ID that doesn't
  exist) doesn't block the rest of the batch — each record is validated
  and saved independently, and the response reports per-record status.

Example sync request:
```json
POST /api/service-logs/sync/
[
  {"client": 4, "service_type": "needle", "client_uuid": "8dd3d5e5-..."},
  {"client": 4, "service_type": "abscess", "client_uuid": "2b053a18-..."}
]
```
Response:
```json
{
  "summary": {"created": 2, "already_synced": 0, "errors": 0},
  "results": [
    {"index": 0, "status": "created", "id": 7, "client_uuid": "8dd3d5e5-..."},
    {"index": 1, "status": "created", "id": 8, "client_uuid": "2b053a18-..."}
  ]
}
```

## Backend setup (Django + MySQL)

### 1. Install and start MySQL
On Ubuntu/Debian:
```bash
sudo apt-get install mysql-server default-libmysqlclient-dev pkg-config
sudo service mysql start
```
(macOS: `brew install mysql`. Windows: install MySQL Community Server from mysql.com.)

### 2. Create the database and a user
```sql
CREATE DATABASE sahyog_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sahyog_user'@'localhost' IDENTIFIED BY 'your-password-here';
GRANT ALL PRIVILEGES ON sahyog_db.* TO 'sahyog_user'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Configure environment variables (optional — sensible localhost defaults exist)
```bash
export DB_NAME=sahyog_db
export DB_USER=sahyog_user
export DB_PASSWORD=your-password-here
export DB_HOST=127.0.0.1
export DB_PORT=3306
```

### 4. Install Python dependencies and run
```bash
cd sahyog_backend  # wherever you cloned this
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser        # for /admin/ access
python manage.py seed_demo_data         # optional: creates demo sites/staff/clients
python manage.py runserver
```

API root: `http://127.0.0.1:8000/api/`
Django admin: `http://127.0.0.1:8000/admin/`

> Note: this was built and tested against **Django 5.1 LTS**, not the
> newest Django release — Django 6.x requires MySQL 8.4+, and 8.0.x
> (what most package managers currently ship) is still extremely common
> in production, so 5.1 + MySQL 8.0 is the more realistic pairing.

### Demo accounts (from `seed_demo_data`)
| username | password | role | site |
|---|---|---|---|
| admin_demo | demopass123 | admin | — (all sites) |
| worker_demo | demopass123 | worker | Raghubir Nagar TI Site |
| worker2_demo | demopass123 | worker | Shadipur OST Unit |

### Key endpoints
| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/token/` | login, returns access + refresh JWT |
| POST | `/api/auth/token/refresh/` | refresh an access token |
| GET | `/api/accounts/me/` | your own role + site |
| GET/POST | `/api/sites/` | list/create sites |
| GET/POST | `/api/clients/` | site-scoped client registry |
| GET/POST | `/api/screenings/` | HIV screening records |
| GET | `/api/screenings/due/` | clients overdue for screening (site-scoped) |
| POST | `/api/screenings/sync/` | idempotent offline batch submission |
| GET/POST | `/api/service-logs/` | needle/abscess/OST visit logs |
| POST | `/api/service-logs/sync/` | idempotent offline batch submission |

### Running tests
```bash
python manage.py test
```
Covers role-scoping (a worker can't see another site's clients),
unauthenticated access rejection, overdue-screening logic, and the
offline-sync idempotency guarantee (resubmitting a batch never creates
duplicates).

## Reports microservice (Flask)

```bash
cd reports_service
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

export DJANGO_API_BASE=http://127.0.0.1:8000/api   # must point at a running Django instance
python app.py
```

Runs on `http://127.0.0.1:5000`. Every request must include the same
`Authorization: Bearer <token>` header used against the Django API —
this service does not issue or validate tokens itself, it forwards them.

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | liveness check |
| GET | `/generate-report?site=<id>` | client/screening/service counts, optionally filtered to one site |
| GET | `/check-reminders` | list of clients currently overdue for screening |

## Project layout

```
sahyog_backend/    Django project settings, root urls.py
accounts/          StaffProfile (role + site), /me/ endpoint
sites/             Site model + viewset
clients/           Client model + site-scoped, audited viewset + tests
screenings/        Screening model (+ client_uuid) + /due/ and /sync/
services/          ServiceLog model (+ client_uuid) + /sync/ + tests
audit/             AuditLogEntry — read/write log for Client records
core/               shared permission classes, site-scoping + bulk-sync mixins, seed_demo_data command
reports_service/   standalone Flask app — compliance reports & reminders
```

## What's next (not yet built)

- Frontend (deliberately skipped for this milestone — API-first)
- On-device local storage + a sync queue in an actual mobile client
  (this backend now supports that pattern; the phone app itself isn't built)
- Actual SMS/WhatsApp dispatch from `/check-reminders` (currently just returns the list)
- Production deployment config (this is tuned for local development)
