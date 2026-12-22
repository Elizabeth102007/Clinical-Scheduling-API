# Clinical Scheduling API

A FastAPI backend for managing patient records and appointments. The project uses PostgreSQL for persistent storage, SQLModel/SQLAlchemy for asynchronous database access, Alembic for schema migrations, and API-key authentication for protected endpoints.

## Features

### Patients
- Create, list, retrieve, update, and delete patient records.
- Paginated listing with `offset` and `limit`.

### Appointments
- Create, list, retrieve, update, and delete appointments.
- Filter appointments by `patient_id`.
- Validate that the referenced patient exists when creating an appointment.
- Paginated listing with `offset` and `limit`.

### API and operations
- FastAPI routers and dependency injection.
- Pydantic/SQLModel request validation and separate create/read/update schemas.
- PostgreSQL with asynchronous SQLAlchemy sessions.
- Alembic-managed database migrations; tables are not created automatically at application startup.
- API-key authentication through the `X-Api-Key` header.
- Public `/health` endpoint.
- Docker and Docker Compose setup.
- Central logging configuration with text and JSON output.
- Request logging with request IDs, HTTP method, route template, status code, and duration.
- Separate business-event logs for successful patient and appointment mutations.

## Technology stack

- Python 3.12
- FastAPI and Uvicorn
- PostgreSQL 16 (Docker Compose)
- SQLModel and SQLAlchemy async
- asyncpg
- Alembic
- Pydantic Settings
- Docker / Docker Compose

## API endpoints

All `/patients/` and `/appointments/` endpoints require a valid API key. `/health` is public.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/patients/` | Create a patient |
| `GET` | `/patients/` | List patients |
| `GET` | `/patients/{patient_id}` | Retrieve a patient |
| `PATCH` | `/patients/{patient_id}` | Update a patient |
| `DELETE` | `/patients/{patient_id}` | Delete a patient |
| `POST` | `/appointments/` | Create an appointment |
| `GET` | `/appointments/` | List appointments; optionally filter by patient |
| `GET` | `/appointments/{appointment_id}` | Retrieve an appointment |
| `PATCH` | `/appointments/{appointment_id}` | Update an appointment |
| `DELETE` | `/appointments/{appointment_id}` | Delete an appointment |
| `GET` | `/health` | Public health check |

The list endpoints accept `offset` and `limit`; `limit` cannot exceed 100. The appointment list also accepts `patient_id`.

Example requests:

```text
GET /patients/?offset=0&limit=20
GET /appointments/?patient_id=1&offset=0&limit=20
```

## Authentication

Send the API key in the `X-Api-Key` header:

```http
X-Api-Key: your-api-key
```

Missing or invalid keys receive `401 Unauthorized`. The key is loaded from the `API_KEY` environment variable and is not hard-coded in the application. Do not commit real keys or `.env` files.

## Logging

Logging is configured centrally in `app/logging_config.py`. The process entry point, `run.py`, loads the settings and configures logging before importing and starting Uvicorn.

Configure logging with:

| Variable | Values | Default | Purpose |
|---|---|---|---|
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` | Minimum log level |
| `LOG_FORMAT` | `text`, `json` | `text` | Log output format |

Two formats are supported:

- `text`: readable timestamp, level, logger name, and message.
- `json`: structured records containing timestamp, level, logger, and message, plus approved event metadata.

### Log categories

The application uses separate named loggers for different responsibilities:

- `app.middleware.request_logging`: records completion of HTTP requests and unhandled request exceptions.
- `app.routers.patients`: records successful patient creation, update, and deletion.
- `app.routers.appointments`: records successful appointment creation, update, and deletion.
- `app.main`: records authentication failures and application lifecycle events.

A successful mutation can therefore produce two records: a router-level business event and a middleware-level HTTP completion event. Both records carry the same `request_id`, allowing them to be correlated. The middleware also returns that ID in the `X-Request-ID` response header.

Request logs record the HTTP method, route template, response status, and duration. They do not record request or response bodies or raw query strings. Business-event logs do not include patient or appointment field values. JSON logging uses an allowlist for additional fields. Exception tracebacks omit exception messages to reduce the risk of exposing sensitive values.

These are operational application logs. They are not a substitute for a healthcare audit trail, access history, or a complete data-governance policy.

## Database migrations

Alembic manages the database schema. The migration environment requires an explicit target so a command cannot silently select a database:

- `-x target=local` uses `DATABASE_URL` from the normal application settings.
- `-x target=render` reads `RENDER_DATABASE_URL` from `.env.render`.

### Apply migrations locally

Without Docker:

```bash
alembic -x target=local upgrade head
```

With Docker Compose:

```bash
docker compose up --build -d
# Apply from inside the API container
docker compose exec api alembic -x target=local upgrade head
```

### Create a migration

Generate the migration from the current SQLModel metadata, then inspect and edit the generated file before applying it:

```bash
alembic -x target=local revision --autogenerate -m "describe the schema change"
alembic -x target=local upgrade head
```

Autogenerate is a starting point, not a replacement for reviewing migration operations, especially for database-specific objects such as PostgreSQL enums.

### Render database migrations

Create a local `.env.render` file containing the external Render database URL:

```dotenv
RENDER_DATABASE_URL=your_render_external_database_url
```

Then run:

```bash
alembic -x target=render upgrade head
```

For Render write commands (`upgrade`, `downgrade`, and `stamp`), the migration environment asks for the database name as confirmation. Never commit `.env.render` or expose its connection string. Existing tables created before Alembic should only be stamped when their schema has been verified to match the baseline migration.

## Run locally without Docker

### Requirements

- Python 3.12
- PostgreSQL accessible from the machine

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/Elizabeth102007/Clinical-Scheduling-API.git
cd Clinical-Scheduling-API
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and provide at least:

- `DATABASE_URL`: an async SQLAlchemy URL, for example `postgresql+asyncpg://USER:PASSWORD@localhost:5432/DATABASE`.
- `API_KEY`: a strong secret value.

Ensure the PostgreSQL database and user exist, then apply migrations and start the application:

```bash
alembic -x target=local upgrade head
python run.py
```

By default, `run.py` listens on port `8080`; set `PORT` to change it. Open `http://localhost:8080/docs` for Swagger UI.

## Run with Docker Compose

You need Docker and the Docker Compose plugin. Create and configure the environment file:

```bash
cp .env.example .env
```

Set the required application and PostgreSQL variables in `.env`, including `API_KEY`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_USER`, `DB_PASSWORD`, and `API_PORT`. Then start the services:

```bash
docker compose up --build -d
```

Apply the schema migration:

```bash
docker compose exec api alembic -x target=local upgrade head
```

The API is available at `http://localhost:<API_PORT>` and the interactive documentation at `http://localhost:<API_PORT>/docs`. The Compose database is published on host port `5433` and listens on port `5432` inside the Docker network. The API container connects to the database service at `db:5432`.

For development with Compose Watch:

```bash
docker compose up --watch
```

The PostgreSQL data is stored in a named volume. The initialization script that creates the application database user runs when the database volume is first initialized; changing the related environment variables does not automatically modify an already-initialized volume.

## Environment variables

| Variable | Purpose |
|---|---|
| `APP_NAME` | FastAPI application title |
| `ENVIRONMENT` | `development`, `production`, or `testing` |
| `API_KEY` | Secret required in the `X-Api-Key` header |
| `PORT` | Port used by `run.py` (default `8080`) |
| `API_PORT` | Host port published by Docker Compose |
| `DATABASE_URL` | Database URL used by the local application and local Alembic target |
| `POSTGRES_DB` | PostgreSQL database name for Compose |
| `POSTGRES_USER` | PostgreSQL administrator username for Compose |
| `POSTGRES_PASSWORD` | PostgreSQL administrator password for Compose |
| `DB_USER` | Application database username for Compose |
| `DB_PASSWORD` | Application database password for Compose |
| `DB_POOL_SIZE` | SQLAlchemy connection pool size |
| `DB_MAX_OVERFLOW` | Additional connections above the pool size |
| `LOG_LEVEL` | Logging threshold |
| `LOG_FORMAT` | `text` or `json` |

Use URL-encoded credentials when a database password contains characters that have special meaning in a URL. Keep `.env` and `.env.render` out of version control.

## Project structure

```text
Clinical-Scheduling-API/
├── app/
│   ├── middleware/
│   │   └── request_logging.py
│   ├── routers/
│   │   ├── appointments.py
│   │   └── patients.py
│   ├── config.py
│   ├── database.py
│   ├── logging_config.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
├── alembic/
│   ├── versions/
│   │   └── 529e6edfe49c_baseline_schema.py
│   └── env.py
├── docker/
│   └── init/
│       └── 01-create-app-user.sql
├── .env.example
├── .dockerignore
├── .gitignore
├── alembic.ini
├── compose.yaml
├── Dockerfile
├── LATER.md
├── requirements.txt
├── run.py
└── README.md
```

## HTTP status codes

The API uses standard HTTP responses, including `200 OK` for successful reads and updates, `201 Created` for creation, `204 No Content` for deletion, `401 Unauthorized` for missing or invalid API keys, `404 Not Found` for missing resources, and `422 Unprocessable Entity` for request validation failures.

## Deployment

The previously configured API documentation URL is:

https://clinical-scheduling-api.onrender.com/docs

For a deployment, configure the required application environment variables in the hosting platform. Apply database migrations deliberately using the Render Alembic target described above; do not assume application startup creates or upgrades tables.
