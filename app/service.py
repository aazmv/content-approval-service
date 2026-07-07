from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import ApprovalAuditEvent, ApprovalRequest, ApprovalStatus, AuditAction
from app.sanitizer import sanitize_mapping
from app.schemas import ApprovalCreate

FINAL_STATUSES = {ApprovalStatus.approved, ApprovalStatus.rejected, ApprovalStatus.canceled}


def get_request_or_404(db: Session, workspace_id: str, request_id: str) -> ApprovalRequest:
    request = db.scalar(
        select(ApprovalRequest)
        .options(selectinload(ApprovalRequest.audit_events))
        .where(ApprovalRequest.workspace_id == workspace_id, ApprovalRequest.id == request_id)
    )
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="approval request not found")
    return request


def list_requests(db: Session, workspace_id: str) -> list[ApprovalRequest]:
    return list(
        db.scalars(
            select(ApprovalRequest)
            .options(selectinload(ApprovalRequest.audit_events))
            .where(ApprovalRequest.workspace_id == workspace_id)
            .order_by(ApprovalRequest.created_at.desc(), ApprovalRequest.id.desc())
        )
    )


def create_request(
    db: Session, workspace_id: str, actor_user_id: str, payload: ApprovalCreate, idempotency_key: str | None
) -> ApprovalRequest:
    if idempotency_key:
        existing = db.scalar(
            select(ApprovalRequest)
            .options(selectinload(ApprovalRequest.audit_events))
            .where(ApprovalRequest.workspace_id == workspace_id, ApprovalRequest.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing

    request = ApprovalRequest(
        workspace_id=workspace_id,
        source_type=payload.source_type,
        source_id=payload.source_id,
        title=payload.title,
        description=payload.description,
        reviewer_user_ids=payload.reviewer_user_ids,
        created_by_user_id=actor_user_id,
        idempotency_key=idempotency_key,
    )
    db.add(request)
    db.flush()
    db.add(
        ApprovalAuditEvent(
            request_id=request.id,
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            action=AuditAction.created,
            details=sanitize_mapping(
                {
                    "sourceType": payload.source_type.value,
                    "sourceId": payload.source_id,
                    "reviewerUserIds": payload.reviewer_user_ids,
                }
            ),
        )
    )
    db.commit()
    return get_request_or_404(db, workspace_id, request.id)


def decide_request(
    db: Session,
    workspace_id: str,
    request_id: str,
    actor_user_id: str,
    action: AuditAction,
    comment: str | None = None,
    reason: str | None = None,
) -> ApprovalRequest:
    request = get_request_or_404(db, workspace_id, request_id)
    if request.status in FINAL_STATUSES:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="approval request is already final")

    now = datetime.now(UTC)
    if action == AuditAction.approved:
        request.status = ApprovalStatus.approved
        request.decision_comment = comment
    elif action == AuditAction.rejected:
        request.status = ApprovalStatus.rejected
        request.decision_reason = reason
    elif action == AuditAction.canceled:
        request.status = ApprovalStatus.canceled
        request.decision_reason = reason
    else:
        raise ValueError(f"unsupported decision action: {action}")

    request.decided_by_user_id = actor_user_id
    request.decided_at = now
    request.updated_at = now
    db.add(
        ApprovalAuditEvent(
            request_id=request.id,
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            action=action,
            details=sanitize_mapping({"comment": comment, "reason": reason}),
        )
    )
    db.commit()
    return get_request_or_404(db, workspace_id, request.id)

