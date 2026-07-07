# approval-service

Backend service for managing content approval requests before publication.

The service owns only the approval workflow. Publications, scenarios, edits, users, and workspaces are external entities and are referenced by IDs.

## Tech Stack

- Python 3.11+
- FastAPI
- SQLAlchemy
- Alembic migrations
- SQLite for simple local runs
- PostgreSQL in Docker Compose
- pytest

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[test,postgres]"
alembic upgrade head
uvicorn app.main:app --reload
```

By default, the service uses a local SQLite database file: `approval.db`.

To run against PostgreSQL, set `DATABASE_URL`:

```bash
export DATABASE_URL='postgresql+psycopg://approval:approval@localhost:5432/approval'
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

## Docker

```bash
docker compose up --build
```

This starts the API and a PostgreSQL database.

## Tests

```bash
pytest
```

## API

```http
GET  /health
GET  /ready
POST /api/v1/workspaces/{workspace_id}/approval-requests
GET  /api/v1/workspaces/{workspace_id}/approval-requests
GET  /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}
POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/approve
POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/reject
POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/cancel
```

## Local Auth Stub

Protected requests must include these headers:

```http
X-Workspace-Id: ws_1
X-User-Id: usr_1
X-Actions: approval:read,approval:create,approval:decide,approval:cancel
```

`X-Workspace-Id` must match `{workspace_id}` in the URL.

Actions:

- `approval:read` allows reading approval requests
- `approval:create` allows creating approval requests
- `approval:decide` allows approve/reject decisions
- `approval:cancel` allows cancellation

## Idempotency

Create requests support the `Idempotency-Key` header.

Repeating `POST /approval-requests` with the same key in the same workspace returns the original approval request and does not create a duplicate.

## Example

Create an approval request:

```bash
curl -X POST http://localhost:8000/api/v1/workspaces/ws_1/approval-requests \
  -H 'Content-Type: application/json' \
  -H 'X-Workspace-Id: ws_1' \
  -H 'X-User-Id: usr_1' \
  -H 'X-Actions: approval:create' \
  -H 'Idempotency-Key: create-pub-123-v1' \
  -d '{
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Instagram reel draft",
    "description": "Needs final approval",
    "reviewerUserIds": ["usr_1", "usr_2"]
  }'
```

Approve it:

```bash
curl -X POST http://localhost:8000/api/v1/workspaces/ws_1/approval-requests/{request_id}/approve \
  -H 'Content-Type: application/json' \
  -H 'X-Workspace-Id: ws_1' \
  -H 'X-User-Id: usr_reviewer' \
  -H 'X-Actions: approval:decide' \
  -d '{"comment": "Approved"}'
```

