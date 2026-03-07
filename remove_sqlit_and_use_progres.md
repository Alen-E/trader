You are a senior distributed systems engineer.

Your task is to refactor the entire AI Trader platform to completely remove SQLite and migrate the user-service to PostgreSQL.

IMPORTANT:
Before implementing anything, scan the ENTIRE codebase to detect:

- Any SQLite usage
- Any sqlite:/// connection strings
- Any SQLite imports
- Any SQLite database files (.db)
- Any SQLite references in Dockerfiles, configs, migrations
- SQLAlchemy engines configured for SQLite

After scanning, perform a safe migration.

------------------------------------

STEP 1 — REMOVE SQLITE COMPLETELY

Search and remove:

sqlite
sqlite3
sqlite:///
*.db files

Replace any SQLite engine code such as:

create_engine("sqlite:///./test.db")

Remove SQLite-specific options like:

connect_args={"check_same_thread": False}

Delete any local database files:
- database.db
- users.db
- test.db

------------------------------------

STEP 2 — CONFIGURE POSTGRES CONNECTION

Implement PostgreSQL connection using environment variables.

Create / update:

user-service/app/core/config.py

Example:

DATABASE_URL=postgresql+psycopg2://postgres:postgres@postgres:5432/ai_trader

Use SQLAlchemy engine:

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

------------------------------------

STEP 3 — UPDATE REQUIREMENTS

Ensure user-service requirements include:

psycopg2-binary
SQLAlchemy
alembic
fastapi
uvicorn

Remove any sqlite dependency.

------------------------------------

STEP 4 — UPDATE DOCKER COMPOSE

Modify docker-compose.yml so user-service connects to postgres container.

Example:

postgres:
  image: postgres:15
  container_name: ai_trader_postgres
  restart: always
  environment:
    POSTGRES_USER: postgres
    POSTGRES_PASSWORD: postgres
    POSTGRES_DB: ai_trader
  ports:
    - "5432:5432"
  volumes:
    - postgres_data:/var/lib/postgresql/data

user-service:
  build: ./user-service
  depends_on:
    - postgres
  environment:
    DATABASE_URL: postgresql+psycopg2://postgres:postgres@postgres:5432/ai_trader
  restart: always

volumes:
  postgres_data:

------------------------------------

STEP 5 — CREATE DATABASE MODELS

Ensure models are created properly.

In user-service startup:

from app.db.base import Base
from app.db.session import engine

Base.metadata.create_all(bind=engine)

------------------------------------

STEP 6 — ADD HEALTHCHECK

Ensure user-service waits for postgres.

Implement retry connection logic before startup.

------------------------------------

STEP 7 — VERIFY AUTH SYSTEM

Ensure the following work using PostgreSQL:

User registration
User login
JWT authentication
Password hashing
User roles (admin / trader)

------------------------------------

STEP 8 — RUN DATABASE MIGRATIONS

If Alembic exists, run migrations.

Otherwise create initial tables.

------------------------------------

STEP 9 — REMOVE DEAD CODE

Remove:

old db configs
duplicate config files
sqlite utilities
test db files

------------------------------------

STEP 10 — TEST FULL SERVICE

Start all containers:

docker compose down -v
docker compose build --no-cache
docker compose up

Verify:

Postgres container is healthy
user-service connects successfully
user-service container is healthy

------------------------------------

STEP 11 — API TEST

Test:

POST /auth/register
POST /auth/login
GET /users/me

Confirm users are stored in PostgreSQL.

------------------------------------

FINAL GOAL

user-service container runs healthy
PostgreSQL is the only database
authentication works
no SQLite anywhere in the codebase