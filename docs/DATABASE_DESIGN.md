# Database Design — TaskFlow Project Management Platform

## 1. Overview & Engine Choice

The platform uses **MySQL 8.0** (`InnoDB` storage engine, `utf8mb4` character set, `utf8mb4_unicode_ci` collation) accessed through **SQLAlchemy 2.0** ORM and managed via **Alembic** migrations.

All primary keys use **UUIDv4 (`CHAR(36)`)** rather than auto-incrementing integers to:
- Prevent sequential ID enumeration in REST URLs (`/api/v1/projects/{id}`).
- Enable safe distributed ID generation without central sequence bottlenecks.

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : "owns (owner_id)"
    USERS ||--o{ PROJECT_MEMBERS : "belongs to"
    PROJECTS ||--o{ PROJECT_MEMBERS : "has members"
    PROJECTS ||--o{ TASKS : "contains"
    USERS ||--o{ TASKS : "creates (created_by)"
    USERS ||--o{ TASKS : "assigned to (assignee_id)"
    USERS ||--o{ TOKEN_BLACKLIST : "revokes JWT"

    USERS {
        char(36) id PK
        varchar(255) email UK
        varchar(50) username UK
        varchar(120) full_name
        varchar(255) hashed_password
        boolean is_active
        datetime(6) created_at
        datetime(6) updated_at
    }

    PROJECTS {
        char(36) id PK
        varchar(150) name
        text description
        enum status "active | archived"
        char(36) owner_id FK
        datetime(6) created_at
        datetime(6) updated_at
    }

    PROJECT_MEMBERS {
        char(36) id PK
        char(36) project_id FK
        char(36) user_id FK
        datetime(6) joined_at
    }

    TASKS {
        char(36) id PK
        char(36) project_id FK
        varchar(200) title
        text description
        enum status "Todo | In Progress | Completed"
        enum priority "Low | Medium | High"
        datetime(6) due_date
        char(36) created_by FK
        char(36) assignee_id FK
        datetime(6) completed_at
        datetime(6) created_at
        datetime(6) updated_at
    }

    TOKEN_BLACKLIST {
        char(36) id PK
        varchar(64) jti UK
        char(36) user_id FK
        datetime(6) expires_at
        datetime(6) revoked_at
    }
```

---

## 3. Normalization & Design Decisions

The schema satisfies **Third Normal Form (3NF)**:
1. **1NF**: Every column holds atomic values; many-to-many project membership is decomposed into `project_members` rather than comma-separated IDs or JSON arrays.
2. **2NF**: Every non-key attribute depends on the entire primary key. `project_members` has a composite uniqueness constraint `(project_id, user_id)` with only `joined_at` as relationship metadata.
3. **3NF**: No transitive dependencies exist. User profile fields live strictly in `users`; project ownership is a direct foreign key `projects.owner_id` rather than duplicated in `tasks` or `project_members`.

### PBAC Alignment (No RBAC)
- Notice there is **no `roles` table** and **no `role` column** on `users` or `project_members`.
- Authorization is evaluated dynamically by the centralized **PBAC engine** using resource and subject attributes stored in these tables:
  - `projects.owner_id` (ownership)
  - `project_members(project_id, user_id)` (membership)
  - `tasks.created_by`, `tasks.assignee_id`, `tasks.status`, and required-field completeness (`title`, `description`, `priority`, `due_date`, `assignee_id`).

---

## 4. Table Specifications, Constraints & Indexes

### 4.1 `users`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `CHAR(36)` | `PRIMARY KEY` | UUIDv4 |
| `email` | `VARCHAR(255)` | `NOT NULL, UNIQUE` | Indexed (`ix_users_email`) |
| `username` | `VARCHAR(50)` | `NOT NULL, UNIQUE` | Indexed (`ix_users_username`) |
| `full_name` | `VARCHAR(120)` | `NOT NULL` | Display name |
| `hashed_password` | `VARCHAR(255)` | `NOT NULL` | Bcrypt hash |
| `is_active` | `BOOLEAN` | `NOT NULL, DEFAULT TRUE` | Soft deactivation flag |
| `created_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |
| `updated_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |

### 4.2 `projects`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `CHAR(36)` | `PRIMARY KEY` | UUIDv4 |
| `name` | `VARCHAR(150)` | `NOT NULL` | Project title |
| `description` | `TEXT` | `NULL` | Optional overview |
| `status` | `ENUM('active','archived')` | `NOT NULL, DEFAULT 'active'` | Supports dashboard active/total stats |
| `owner_id` | `CHAR(36)` | `NOT NULL, FK -> users(id) ON DELETE RESTRICT` | Project owner for PBAC |
| `created_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |
| `updated_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |

- **Indexes**: `ix_projects_owner_id`, `ix_projects_status`

### 4.3 `project_members`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `CHAR(36)` | `PRIMARY KEY` | UUIDv4 |
| `project_id` | `CHAR(36)` | `NOT NULL, FK -> projects(id) ON DELETE CASCADE` | Deleting a project removes memberships |
| `user_id` | `CHAR(36)` | `NOT NULL, FK -> users(id) ON DELETE CASCADE` | Deleting a user removes memberships |
| `joined_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |

- **Constraints**: `UNIQUE KEY uq_project_member (project_id, user_id)` prevents duplicate memberships.
- **Indexes**: `ix_project_members_project_id`, `ix_project_members_user_id`

### 4.4 `tasks`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `CHAR(36)` | `PRIMARY KEY` | UUIDv4 |
| `project_id` | `CHAR(36)` | `NOT NULL, FK -> projects(id) ON DELETE CASCADE` | Parent project |
| `title` | `VARCHAR(200)` | `NOT NULL` | Task summary |
| `description` | `TEXT` | `NULL` | Required before marking `Completed` |
| `status` | `ENUM('Todo','In Progress','Completed')` | `NOT NULL, DEFAULT 'Todo'` | Workflow state |
| `priority` | `ENUM('Low','Medium','High')` | `NOT NULL, DEFAULT 'Medium'` | Task priority |
| `due_date` | `DATETIME(6)` | `NULL` | Required before marking `Completed` |
| `created_by` | `CHAR(36)` | `NOT NULL, FK -> users(id) ON DELETE RESTRICT` | Creator for PBAC `task:update` |
| `assignee_id` | `CHAR(36)` | `NULL, FK -> users(id) ON DELETE SET NULL` | Assignee for PBAC `task:update` & `task:complete` |
| `completed_at` | `DATETIME(6)` | `NULL` | Set when transitioned to `Completed` |
| `created_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |
| `updated_at` | `DATETIME(6)` | `NOT NULL` | UTC timestamp |

- **Indexes**:
  - `ix_tasks_project_status_priority (project_id, status, priority)` — accelerates project-scoped filtering & pagination.
  - `ix_tasks_assignee_id`, `ix_tasks_created_by`, `ix_tasks_due_date`

### 4.5 `token_blacklist`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `CHAR(36)` | `PRIMARY KEY` | UUIDv4 |
| `jti` | `VARCHAR(64)` | `NOT NULL, UNIQUE` | JWT unique identifier |
| `user_id` | `CHAR(36)` | `NOT NULL, FK -> users(id) ON DELETE CASCADE` | Token owner |
| `expires_at` | `DATETIME(6)` | `NOT NULL` | Enables TTL cleanup jobs |
| `revoked_at` | `DATETIME(6)` | `NOT NULL` | Logout timestamp |

---

## 5. Scalability Considerations

1. **Composite Indexing**: `ix_tasks_project_status_priority` matches the primary query pattern (`WHERE project_id = ? AND status = ? AND priority = ? ORDER BY created_at DESC LIMIT ? OFFSET ?`).
2. **Stateless JWT + Revocation Pruning**: Only logged-out, non-expired JTIs are stored in `token_blacklist`, keeping the table small and indexable; expired rows can be purged periodically.
3. **Referential Integrity**: `ON DELETE CASCADE` on `project_members` and `tasks(project_id)` keeps cleanup atomic; `ON DELETE SET NULL` on `tasks(assignee_id)` preserves task history if an assignee leaves.
4. **Connection Pooling**: SQLAlchemy is configured with `pool_pre_ping=True` and configurable pool sizing for MySQL.
