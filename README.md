# TaskFlow — Lightweight Project Management Platform

A production-ready Project Management Platform inspired by Jira and Trello, built with **Python (FastAPI)**, **React.js (Vite)**, **MySQL 8.0**, and **Docker Compose**.

---

## 1. Project Overview

TaskFlow enables teams to organize projects, manage project memberships, and track tasks across workflow stages (`Todo`, `In Progress`, `Completed`) with priorities (`Low`, `Medium`, `High`), search, filtering, pagination, and drag-and-drop Kanban updates.

Key engineering highlights:
- **JWT Authentication** with bcrypt password hashing and server-side token revocation (`token_blacklist`) on logout.
- **Policy-Based Access Control (PBAC)** — **no RBAC** is used anywhere. All authorization checks are centralized in `authorize(user, action, resource)` and driven by configurable JSON rules.
- **Clean Architecture** separating Routers, Services, Repositories, ORM Models, and Authorization.

---

## 2. Architecture Overview

```text
project-management-platform/
├── .github/workflows/ci.yml       # GitHub Actions CI (pytest, Vite build, Docker build)
├── backend/
│   ├── alembic/                   # MySQL schema migrations
│   ├── app/
│   │   ├── api/v1/                # FastAPI REST routers (auth, dashboard, users, projects, tasks, health)
│   │   ├── authorization/         # Centralized PBAC engine (pbac.py + policies.json)
│   │   ├── core/                  # Config, JWT/bcrypt security, exceptions, logging
│   │   ├── db/models/             # SQLAlchemy 2.0 ORM models
│   │   ├── repositories/          # Data access layer
│   │   ├── schemas/               # Pydantic v2 schemas & response envelopes
│   │   └── services/              # Business logic + PBAC enforcement
│   ├── tests/                     # Pytest API & PBAC test suite
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/client.js          # Fetch client with JWT & error normalization
│   │   ├── components/Layout.jsx  # Responsive sidebar shell & auth guard
│   │   ├── context/AuthContext.jsx
│   │   └── pages/                 # Login, Register, Dashboard, Projects, ProjectDetail (Kanban), TaskDetail
│   └── Dockerfile
├── docs/
│   ├── DATABASE_DESIGN.md         # ERD, 3NF normalization, constraints & scalability
│   └── postman_collection.json    # Importable Postman v2.1 collection
├── docker-compose.yml
└── .env.example
```

---

## 3. Technology Choices

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | Python + FastAPI | High-performance async-capable REST API with automatic OpenAPI/Swagger docs and Pydantic v2 validation. |
| **ORM & Migrations** | SQLAlchemy 2.0 + Alembic | Explicit relational modeling, type-safe queries, and versioned MySQL schema migrations. |
| **Database** | MySQL 8.0 (`InnoDB`, `utf8mb4`) | Reliable ACID transactions, foreign key integrity, and composite indexing for filtered task queries. |
| **Authorization** | Custom JSON-driven PBAC | Evaluates attribute & state conditions (`owner_id`, `created_by`, `assignee_id`, `status`) cleanly without RBAC roles. |
| **Frontend** | React.js + Vite | Fast SPA with React Router, responsive CSS layout, form validation, and native HTML5 drag-and-drop Kanban. |
| **Containerization** | Docker + Docker Compose | Single-command startup with MySQL healthcheck and automatic Alembic migration on backend boot. |

---

## 4. Docker Instructions (Recommended)

```bash
cp .env.example .env
docker compose up --build
```

Services started:
- **React.js Frontend**: http://localhost:5173
- **FastAPI Backend & Swagger Docs**: http://localhost:8000/docs
- **MySQL 8.0**: `localhost:3306`

---

## 5. Local Setup Instructions (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Activate venv, then:
pip install -r requirements.txt
# Point DATABASE_URL in .env to a running MySQL instance
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Running Tests
```bash
cd backend
pytest -v
```

---

## 6. Environment Variables

| Variable | Description | Default / Example |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy MySQL connection string | `mysql+pymysql://taskflow_user:taskflow_password@db:3306/taskflow_db` |
| `JWT_SECRET_KEY` | Secret key for signing JWTs | `change-this-to-a-long-random-secret-key-in-production` |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime in minutes | `60` |
| `CORS_ORIGINS` | Allowed frontend origins | `["http://localhost:5173","http://localhost:3000"]` |
| `PBAC_POLICY_PATH` | Path to JSON PBAC policy config | `app/authorization/policies.json` |
| `VITE_API_BASE_URL` | Backend API base URL for React | `http://localhost:8000/api/v1` |

---

## 7. API Documentation

Interactive **Swagger UI** is available at `http://localhost:8000/docs` (and OpenAPI JSON at `/openapi.json`). A ready-to-import Postman collection is provided at [`docs/postman_collection.json`](docs/postman_collection.json).

### Key Endpoints (`/api/v1`)
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`
- **Dashboard & Users**: `GET /dashboard/stats`, `GET /users?q=...`
- **Projects**: `GET /projects`, `POST /projects`, `GET /projects/{id}`, `PATCH /projects/{id}`, `DELETE /projects/{id}`
- **Members**: `POST /projects/{id}/members`, `DELETE /projects/{id}/members/{user_id}`
- **Tasks**: `GET /projects/{id}/tasks?status=&priority=&search=&page=&page_size=`, `POST /projects/{id}/tasks`, `GET /tasks/{id}`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`

---

## 8. PBAC Authorization Rules

All rules are defined in [`backend/app/authorization/policies.json`](backend/app/authorization/policies.json) and enforced via `authorize(user, action, resource)`:
- `project:view`: Requesting user must be a member of the project.
- `project:update` / `project:delete` / `project:manage_members`: Requesting user must be `project.owner_id`.
- `task:create` / `task:view`: Requesting user must be a member of the parent project.
- `task:update`: Requesting user must be `task.created_by` OR `task.assignee_id`.
- `task:delete`: `task.status == "Todo"` AND requesting user is `project.owner_id`.
- `task:complete`: Task must have an `assignee_id` AND all required fields (`title`, `description`, `priority`, `due_date`, `assignee_id`) populated.

---

## 9. Assumptions & Trade-offs Considered

1. **UUIDv4 Primary Keys (`CHAR(36)`) vs Auto-Increment `BIGINT`**: Chose UUIDv4 to prevent sequential ID enumeration in API URLs and support distributed ID generation, at the slight cost of larger index keys in MySQL.
2. **JSON-driven PBAC vs OPA/Casbin**: Built a lightweight, zero-dependency JSON policy engine tailored to domain attributes (`owner_id`, `created_by`, `assignee_id`, `status`), keeping deployment simple while remaining configurable without code changes.
3. **JWT Blacklist Table vs Redis**: Stored revoked JTIs in MySQL `token_blacklist` to keep the required infrastructure minimal (`MySQL + FastAPI + React`); in high-throughput production, this can be swapped to Redis with TTL expiration via `TokenRepository`.
4. **In-Memory SQLite for Unit/API Tests**: `pytest` uses an isolated in-memory SQLite database so CI and local tests run fast with zero external DB setup, while Alembic migrations target MySQL 8.0 (`InnoDB`, `utf8mb4`).
