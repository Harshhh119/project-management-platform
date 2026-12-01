# TaskFlow — Lightweight Project Management Platform

A production-oriented Project Management Platform (inspired by Jira/Trello) built with **Python (FastAPI)**, **MySQL 8.0**, **React.js**, and **Docker**, implementing **JWT Authentication** and a centralized, configurable **Policy-Based Access Control (PBAC)** engine (no RBAC).

> **Current Scope**: Completed up through **Database Design** (Architecture, Docker Compose, MySQL Schema & Alembic Migrations, JWT Auth, PBAC Engine, Project & Task REST APIs, and Automated Tests, plus React.js Docker scaffold).

---

## Architecture Overview

```text
backend/
├── alembic/                  # MySQL schema migrations (001_initial_schema.py)
├── app/
│   ├── api/v1/               # FastAPI routers (auth, projects, tasks, health)
│   ├── authorization/        # Centralized PBAC engine (pbac.py + policies.json)
│   ├── core/                 # Settings, JWT/bcrypt security, exceptions, logging
│   ├── db/models/            # SQLAlchemy 2.0 ORM models (User, Project, ProjectMember, Task, TokenBlacklist)
│   ├── repositories/         # Data access layer
│   ├── schemas/              # Pydantic v2 request/response envelopes
│   └── services/             # Business logic + PBAC enforcement
└── tests/                    # Pytest API & PBAC test suite
frontend/                     # React.js + Vite scaffold
docs/DATABASE_DESIGN.md       # ERD, 3NF normalization, constraints & scalability
```

---

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

- **Backend API & Swagger Docs**: http://localhost:8000/docs
- **React.js Frontend**: http://localhost:5173
- **MySQL 8.0**: `localhost:3306`

---

## Local Backend Tests

```bash
cd backend
pytest -v
```
