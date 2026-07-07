from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ApprovalStatus, AuditAction, SourceType


class ApprovalCreate(BaseModel):
    source_type: SourceType = Field(alias="sourceType")
    source_id: str = Field(min_length=1, max_length=256, alias="sourceId")
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    reviewer_user_ids: list[str] = Field(min_length=1, max_length=50, alias="reviewerUserIds")


class ApproveRequest(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class CancelRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class AuditEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    actor_user_id: str = Field(alias="actorUserId")
    action: AuditAction
    details: dict
    created_at: datetime = Field(alias="createdAt")


class ApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    workspace_id: str = Field(alias="workspaceId")
    source_type: SourceType = Field(alias="sourceType")
    source_id: str = Field(alias="sourceId")
    title: str
    description: str | None
    reviewer_user_ids: list[str] = Field(alias="reviewerUserIds")
    status: ApprovalStatus
    created_by_user_id: str = Field(alias="createdByUserId")
    decided_by_user_id: str | None = Field(alias="decidedByUserId")
    decision_comment: str | None = Field(alias="decisionComment")
    decision_reason: str | None = Field(alias="decisionReason")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    decided_at: datetime | None = Field(alias="decidedAt")
    audit_events: list[AuditEventResponse] = Field(alias="auditEvents")
