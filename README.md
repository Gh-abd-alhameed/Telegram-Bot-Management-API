# Telegram Bot Management API

> FastAPI-based platform for managing AI-powered Telegram bots, users, roles, permissions, API keys, and datasets via PostgreSQL and ChromaDB.

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Technology Stack](#technology-stack)
4. [Installation](#installation)
5. [Configuration (.env)](#configuration-env)
6. [Running the Server](#running-the-server)
7. [Running Tests](#running-tests)
8. [API Structure Overview](#api-structure-overview)
9. [Database Schema](#database-schema)
10. [License & Maintenance](#license--maintenance)

---

## 📦 Project Overview

This project is a comprehensive FastAPI backend for managing AI training research datasets. It provides:

- **Dual authentication**: JWT for admin dashboard + JWT/API-key for end-user panel
- **RBAC (Role-Based Access Control)**: Two principal tables (`admins`, `users`) with shared role/permission catalog
- **Dataset management**: CRUD for AI training datasets with categories, many-to-many associations, protection flags
- **Vector search integration**: PostgreSQL + pgvector + ChromaDB (currently paused at startup)
- **Telegram bot integration**: Bot registration, webhook management, per-department chat support
- **API key lifecycle**: SHA-256 digest storage, one-time display, non-expiry tracking
- **Audit logging**: Full operation trail with actor/resource tracking
- **Row-level protection**: System/admin accounts protected, regular rows modifiable with permission checks
- **Rate limiting**: Per-route limits via slowapi, global fallback

The design enforces **separation of concerns**: admins and end users live in different tables with independent id sequences, and JWT tokens carry a `principal_type` claim (`admin`/`user`) to prevent cross-replay attacks.

## ✨ Key Features

| Feature | Description |
|---|---|
| **Admin Panel** (`/api/v1/admin/`) | Full CRUD for users, roles, permissions, datasets, AI servers/models, Telegram bots |
| **User Panel** (`/api/v1/user/`) | Account management, dataset upload, API key management, Telegram bots |
| **Authentication** | JWT (`/admin/auth/login`, `/user/auth/login`) + API keys (`X-API-Key` header) |
| **RBAC** | 65 permission codes, roles scoped to `admin`/`user`/`both`, granular enforcement |
| **Row Protection** | `is_system`/`is_protected` flags enforce frozen rows for system accounts only |
| **Dashboard Summary** | `GET /admin/dashboard/summary` and `GET /user/dashboard` (read-only aggregates) |
| **Telegram Integration** | Bot creation, webhook setup, per-chat `is_active` control, department scoping |
| **AI Model Management** | AI servers, model definitions, capabilities, priority/timeout configuration |
| **Semantic Search** | pgvector HNSW index in PostgreSQL; ChromaDB integration stubbed/paused |
| **Audit Logging** | Full operation trail stored in `audit_logs` table with JSON `changes` payload |
| **Caching** | Redis dashboard/summary cache with cross-panel invalidation on writes |

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.13+ |
| **Web Framework** | FastAPI 0.142.x |
| **ASGI Server** | Uvicorn 0.54.x |
| **ORM** | SQLAlchemy 2.x (async) |
| **Database** | PostgreSQL 17 (primary), pgvector for vector storage |
| **Migration** | Alembic 1.20.x |
| **Vector Store** | ChromaDB (startup call disabled; module files remain) |
| **Auth** | PyJWT 2.15.1 + HS256 algorithm |
| **API Keys** | SHA-256 digest storage, `secrets.token_urlsafe(32)` generation |
| **Rate Limiting** | slowapi 0.1.10 |
| **Caching** | Redis 8.1.x (via `redis.asyncio`) |
| **Telegram** | httpx client, stubbed in tests |
| **Testing** | pytest 9.1.x + pytest-asyncio |
| **Dependency Injection** | FastAPI `Depends` |
| **Serialization** | Pydantic 2.13.x (v2) |

## 📥 Installation

### 1. Clone the repository

```bash
git clone https://github.com/Gh-abd-alhameed/Telegram-Bot-Management-API.git
cd Telegram-Bot-Management-API
```

### 2. Create a virtual environment

```bash
python -m venv .venv
.\.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/macOS
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Copy the example env file and adjust:

```bash
copy templates\.env.example .env
# Edit .env with your values
```

### 5. Initialize the database

```bash
# Create the database (ensure PostgreSQL is running)
createdb telegram_bot_management  # or your preferred DB name

# Run Alembic migrations to head
alembic upgrade head

# Seed the permission catalog + SUPER_ADMIN account
python -m scripts.seed_permissions
python -m scripts.bootstrap_admin
```

### 6. Run the server

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 5000
```

Visit `http://localhost:5000/admin` for the admin UI.
Visit `http://localhost:5000/user` for the user UI.

## ⚙️ Configuration (.env)

Create a `.env` file at the project root. Important variables:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://localhost:5432/telegram_bot_management` | PostgreSQL connection string (asyncpg driver) |
| `SECRET_KEY` | `change-me-in-production` | JWT signing secret (32+ bytes recommended) |
| `ALGORITHM` | `HS256` | JWT signing algorithm (HS256 = HMAC-SHA256) |
| `ACCESS_TOKEN_EXPIRE_DAYS` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token lifetime |
| `PUBLIC_BASE_URL` | `http://localhost:5000` | Externally reachable URL for Telegram webhook |
| `SEED_ON_STARTUP` | `true` | Auto-seed permission catalog & admin account on startup |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `RATE_LIMIT_STORAGE_URI` | `memory://` | Counter storage: `memory://` or `redis` |
| `BOOTSTRAP_ADMIN_USERNAME` | `admin` | Default admin username |
| `BOOTSTRAP_ADMIN_EMAIL` | `admin@example.com` | Default admin email |
| `BOOTSTRAP_ADMIN_PASSWORD` | `Admin@123` | Default admin password (change before production) |
| `BOOTSTRAP_ADMIN_NAME` | `Administrator` | Default admin display name |
| `LOCAL_MODEL_PATH` | — | Path to SentenceTransformer model (if caching embeddings locally) |

> **⚠️ Security notes**:
> - Never commit `.env` to version control
> - Change `SECRET_KEY` and admin passwords before production
> - Set `PUBLIC_BASE_URL` to a real domain reachable by Telegram
> - Use `REDIS_URL` with `redis://` scheme (the `http://` → `redis://` normalization happens automatically)

## 🚀 Running the Server

```bash
# Development with reload
uvicorn main:app --reload --host 127.0.0.1 --port 5000

# Production (without reload)
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 🧪 Running Tests

All tests run against the isolated `telegram_bot_management` database only.

```bash
# Run full test suite
python -m pytest -q

# Run specific test file
python -m pytest -q tests/test_users.py

# Run with coverage
python -m pytest --cov=app --cov=models --cov=services

# Skip Redis-dependent tests (if Redis unavailable)
# The test suite includes autouse fixtures that stub ChromaDB and embedding service
```

**Test coverage summary** (last verified run):
- **553 tests passed**, 17 skipped
- Covers: CRUD, pagination, RBAC, scope/department boundaries, API-key lifecycle, row-protection policy, startup seed, read-only permission catalog, schema/migration state, dashboard summary, and permission-seed script

> **Note**: The Telegram Bot API is never reached from the suite — `tests/telegram_stub.py` replaces the client through an autouse fixture. The embedding service is stubbed; the application lifespan (which loads the real SentenceTransformer) is not executed during tests.

## 🌐 API Structure Overview

### Admin Routes (`/api/v1/admin/`)

| Resource | Prefix | Auth | Key Permissions |
|---|---|---|---|
| Users | `/users` | JWT (`admin`) | `admin_account_view`, `admin_account_create`, `admin_account_update`, `admin_account_delete` |
| Roles | `/role` | JWT (`admin`) | `admin_role_assign`, `admin_role_delete` |
| Permissions | `/permission` | JWT (`admin`) | `admin_account_view` (read only) |
| Scopes | `/scopes` | JWT (`admin`) | — |
| Departments | `/departments` | JWT (`admin`) | — |
| Admin Roles | `/admin-roles` | JWT (`admin`) | — |
| API Key Roles | `/api-key-roles` | JWT (`admin`) | — |
| API Key Role Permissions | `/api-key-role-permissions` | JWT (`admin`) | — |
| API Keys | `/api-keys` | JWT (`admin`) | — |
| AI Training Datasets | `/ai-datasets` | JWT (`admin`) | — |
| AI Servers | `/ai-servers` | JWT (`admin`) | — |
| AI Models | `/ai-models` | JWT (`admin`) | — |
| Telegram Bots | `/telegram-bots` | JWT (`admin`) | — |
| Telegram Chats | `/telegram-chats` | JWT (`admin`) | — |
| Auth | `/auth` | JWT (`admin`) | — |
| Me | `/me` | JWT (`admin`) | — |
| Dashboard | `/dashboard` | JWT (`admin`) | Read-only |

### User Routes (`/api/v1/user/`)

| Resource | Prefix | Auth | Key Permissions |
|---|---|---|---|
| Auth | `/auth` | JWT **or** API key (`X-API-Key`) | — |
| Me | `/me` | JWT **or** API key (`X-API-Key`) via `get_current_principal` | — |
| Datasets | `/datasets` | JWT **or** API key (`X-API-Key`) | `user_datasets_view` / `user_datasets_create` |
| Categories | `/categories` | JWT **or** API key (`X-API-Key`) | — |
| API Keys | `/api-keys` | JWT **or** API key (`X-API-Key`) | — |
| API Key Roles | `/api-key-roles` | JWT **or** API key (`X-API-Key`) | — |
| Telegram Bots | `/telegram-bots` | JWT **or** API key (`X-API-Key`) | — |
| Dashboard | `/dashboard` | JWT **or** API key (`X-API-Key`) | Read-only |

> **Auth separation**: `/api/v1/admin/...` and `/api/v1/user/...` are **never merged**. A JWT minted for one table is rejected with `401` on the other.

## 💾 Database Schema

The project uses PostgreSQL 17 with the following key tables:

| Table | Key Columns | Constraints |
|---|---|---|
| `users` | `id`, `username`, `email`, `is_active`, `is_protected` | FK → departments, scopes; UNIQUE username, email |
| `admins` | `id`, `username`, `email`, `is_system`, `is_protected` | FK → departments, scopes; UNIQUE username, email |
| `roles` | `id`, `role_key`, `applies_to` (`admin`/`user`/`both`) | FK → permissions (many-to-many) |
| `permissions` | `id`, `group_name`, `display_name`, `backend_code` | UNIQUE `backend_code`; read-only via API |
| `api_keys` | `id`, `user_id`, `key_hash` (SHA-256), `is_active` | UNIQUE `key_hash`; FK → users (CASCADE delete) |
| `ai_training_datasets` | `id`, `title`, `content`, `content_vector` (VECTOR), `user_id`/`admin_id` XOR | Check: `(user_id IS NULL) <> (admin_id IS NULL)` |
| `telegram_bots` | `id`, `bot_token`, `bot_type`, `admin_id`/`user_id` XOR | Check: `(bot_type='system' AND user_id IS NULL) OR (bot_type='user' AND user_id IS NOT NULL AND admin_id IS NULL)` |
| `sessions` | `id`, `admin_id`/`user_id` XOR, `refresh_token_hash` | Check: exactly one owner; FK → admins/users |
| `audit_logs` | `id`, `actor_type`, `actor_id`, `action`, `changes` (JSON) | Check valid actor type |

**Important constraints**:
- `ck_ai_training_datasets_exactly_one_owner`: Ensures every dataset has exactly one owner (either `user_id` or `admin_id`, not both/neither)
- `ck_telegram_bots_owner_matches_type`: Enforces bot type ownership rules
- `ck_sessions_exactly_one_owner`: Ensures session belongs to exactly one principal
- Row protection: `is_system`/`is_protected` flags enforce frozen rows for system accounts only

The full `db.sql` file generated from the models contains all `CREATE TABLE`, indexes, and check constraints.

## 📂 Project Structure (Key Directories)

```
server-python-learning/
├── app/                          # Main FastAPI application
│   ├── main.py                   # App entry point + lifespan
│   ├── api/                      # API v1 routes
│   │   ├── v1/                   # Admin + user routers
│   │   │   ├── admin/            # Dashboard endpoints
│   │   │   └── user/             # End-user panel endpoints
│   │   └── schemas/              # Pydantic schemas (v2)
│   ├── core/                     # Core configs & utilities
│   │   ├── config.py             # Settings from env vars
│   │   ├── cache.py              # Redis cache layer
│   │   ├── rate_limit.py         # slowapi configuration
│   │   ├── permissions.py        # Permission catalog (65 codes)
│   │   └── enums.py              # RoleAppliesTo, TelegramBotType
│   ├── models/                   # SQLAlchemy ORM models
│   │   ├── base.py               # Base class
│   │   └── reference.py          # All table definitions
│   ├── services/                 # Business logic
│   │   ├── initial_data.py       # Startup seed (idempotent)
│   │   ├── protection.py         # Row-protection enforcement
│   │   ├── auth_service.py       # JWT creation/verification
│   │   ├── authorization.py      # Admin authorization
│   │   ├── unified_authorization.py  # User + API-key auth
│   │   ├── api_key_service.py    # API key management
│   │   ├── audit_service.py      # Audit logging
│   │   ├── embedding_service.py  # SentenceTransformer wrapper
│   │   ├── vector_service.py     # ChromaDB boundary (paused)
│   │   ├── telegrm_service.py    # Telegram Bot API client
│   │   └── background_task.py    # Background jobs
│   ├── db/                       # Database helpers
│   │   ├── postgres.py           # Async engine & session
│   │   └── chroma.py             # ChromaDB client (disabled at startup)
│   ├── helper/                   # Utilities
│   │   └── utils.py              # bcrypt, SHA-256 mask, URL builder
│   ├── scripts/                  # CLI seed/boot scripts
│   │   ├── seed_permissions.py   # Idempotent permission seeding
│   │   └── bootstrap_admin.py    # SUPER_ADMIN + first admin
│   ├── alembic/                  # Migration history
│   │   └── versions/             # Alembic revision files
│   └── tests/                    # Full test suite (553+ tests)
├── alembic.ini
├── requirements.txt              # Pinned dependencies
├── db.sql                        # Full DDL schema (generated from models)
├── .env                          # Environment variables (gitignored)
└── templates/                    # Project templates
```

## 🔍 License & Maintenance

- **License**: Private / In-house (no public license declared)
- **Maintainer**: Project-specific team
- **Version**: 1.0.0
- **Last verified**: 2026-10-27 — 553 passed, 17 skipped, 0 failed (full suite)
- **Known issues**: 
  - ChromaDB startup call is intentionally disabled (`init_chroma()` commented out in `main.py`)
  - `alembic.ini` contains a fallback URL with placeholder credentials (per §10 of PROJECT_STRATEGY.md)
  - CORS configured as `allow_origins=["*"]` with `allow_credentials=True` — restrict for production

---

*This README is generated as part of task T-2026-12-06-setup-sql-docs-requirements. For detailed implementation notes, see the accompanying `TASK.md` and strategy documents in `project-specific/current-app/strategies/`.*
