# DESIGN

## Data Model

`approval_requests` stores an approval request, its workspace, external source reference (`source_type`, `source_id`), reviewer IDs, current status, and final decision data.

Supported statuses:

- `pending`
- `approved`
- `rejected`
- `canceled`

`approval_audit_events` stores every successful state-changing action: who performed it, what changed, when it happened, and safe action details. Audit events are returned together with approval requests.

## Service Boundaries

The service owns the approval workflow only.

It does not implement publications, scenarios, ready-made materials, users, or workspaces. Those entities are treated as external systems and are referenced by IDs. Validating that these external entities actually exist is intentionally left to future integrations or upstream services.

## Workspace Isolation

All approval request queries are scoped by `workspace_id`.

The local auth stub requires `X-Workspace-Id` to match the workspace ID from the URL. A request with mismatched workspace context returns `403 Forbidden`. A request with a valid workspace context but an approval request ID from another workspace returns `404 Not Found`.

## Idempotency

Create operations support the `Idempotency-Key` header.

The database has a unique constraint on `(workspace_id, idempotency_key)`, so the same client request cannot create duplicates within one workspace. If a create request is repeated with the same idempotency key, the service returns the original approval request.

## Final States

`approved`, `rejected`, and `canceled` are final statuses.

Once an approval request reaches a final status, another approve/reject/cancel action returns `409 Conflict`. This prevents a request from moving between final states.

## Events and Integrations

The current implementation records domain-like events in `approval_audit_events`.

This is intentionally close to an outbox-friendly design. A future version can add a dedicated outbox table or message broker publisher while reusing the same sanitized event payloads and writing them transactionally together with the approval state change.

## Sensitive Data Handling

The public API model does not accept provider payloads, signed URLs, storage keys, credentials, or media payloads.

Audit details are passed through a sanitizer that redacts fields whose names look sensitive, including:

- token
- secret
- email
- storage key
- signed URL
- provider URL
- provider payload
- credentials
- password

The goal is to avoid leaking secrets, tokens, emails, storage keys, signed URLs, provider URLs, or raw provider payloads into public responses, logs, or future events.

## Known Trade-offs

SQLite is the default database for easy local startup, while Docker Compose uses PostgreSQL.

For production use, the service should add stronger concurrent decision protection, such as optimistic locking or row-level locks, plus real authentication/authorization and a proper transactional outbox publisher.

