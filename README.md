# aula-api

Multi-tenant REST API for **attendance (QR check-in) and grading** in Mexican basic-education (K-9) schools.
It is a clean, standalone re-implementation of the core of [Bitácora Escolar](https://bitacoraescolar.app),
the school-management SaaS I built and run in production, written to show how I design and test a backend.

![CI](https://img.shields.io/badge/CI-GitHub_Actions-blue) ![coverage](https://img.shields.io/badge/coverage-98%25-brightgreen) ![python](https://img.shields.io/badge/python-3.12-blue)

## What it does

| Feature | Endpoint | Notes |
|---|---|---|
| Login (JWT) | `POST /auth/token` | OAuth2 password flow, bcrypt hashes |
| Teacher's groups | `GET /groups` | Teachers see only their groups, principals see the whole school |
| QR check-in at the gate | `POST /attendance/scan` | Marks *present* or *late* (after 07:15 local time); duplicate scans → `409` |
| Manual roll call | `PUT /attendance` | Idempotent upsert, used to correct records |
| Grades | `PUT /grades` | SEP 5-10 scale, max one decimal, validated in the schema |
| Group report | `GET /reports/groups/{id}` | Attendance rate, final grade (truncated, as on official report cards) and **at-risk flag** |
| Parent view | `GET /reports/my-children` | Parents only ever see their own children |

## Architecture

```mermaid
flowchart LR
  client[Web / mobile client] -->|JWT| api[FastAPI routers]
  api --> rbac[Role check\nprincipal · teacher · parent]
  rbac --> tenancy[Tenant guard\nget_owned → 404 across schools]
  tenancy --> services[Domain services\ngrading · attendance · risk]
  services --> orm[SQLAlchemy 2.0]
  orm --> pg[(PostgreSQL 16)]
```

**Key decisions**

- **Row-level multi-tenancy.** Every tenant-owned table has `school_id`; all reads go through `get_owned()`,
  which returns **404 instead of 403** for other schools so IDs never leak. Tests assert isolation explicitly.
- **Business rules live in pure functions** (`app/services`) so they are unit-tested without a database.
  Example: final grades are *truncated* to one decimal (9.36 → 9.3), matching official SEP report cards.
- **Database constraints, not just code.** `UNIQUE(student_id, day)` makes double check-ins impossible even under
  concurrent scans; the API maps the integrity error to `409 Conflict`.
- **Opaque QR tokens** (`secrets.token_urlsafe`) instead of student IDs, so a printed card reveals nothing.

## Run it

```bash
docker compose up --build          # API on http://localhost:8000/docs
docker compose exec api python -m app.cli seed   # demo login: teacher@demo.mx / demo1234
```

## Tests

```bash
pip install -r requirements-dev.txt
DATABASE_URL=postgresql+psycopg://postgres@localhost:5432/aula_test pytest --cov=app
```

28 tests (unit + API, against a real PostgreSQL), **98 % coverage**. CI runs `ruff`, the test suite with a
Postgres service container and a Docker build on every push.

```
app/
  routers/      auth · groups · attendance · grades · reports
  services/     grading.py · attendance.py   (pure business rules)
  tenancy.py    tenant guard
  security.py   bcrypt + JWT + role dependencies
tests/          fixtures build two schools so every test can check isolation
```

## Copyright

© 2026 Gabriel Jaciel Cruz Galicia. All rights reserved.

This repository is public **only as a portfolio sample** so reviewers can read the code. No license is granted:
you may not copy, modify, redistribute or use this code, in whole or in part, without written permission.
The production code of Bitácora Escolar is not part of this repository.

Contact: gabrieljacielcruz@gmail.com · [gabrieljcg.com](https://gabrieljcg.com)

