from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.deps import get_admin_user, get_current_user, get_db
from app.models import (
    Dispute,
    DisputeStatus,
    ModerationAction,
    ModerationActionType,
    ModerationStatus,
    Review,
    User,
)
from app.schemas import DisputeCreateRequest, DisputeResolveRequest, DisputeResponse
from app.services.business import audit

router = APIRouter(prefix="/disputes", tags=["disputes"], dependencies=[Depends(rate_limit)])


@router.post("/create", response_model=DisputeResponse, status_code=status.HTTP_201_CREATED)
def create_dispute(
    payload: DisputeCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    review = db.query(Review).filter(Review.id == payload.review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    if current_user.id not in {review.reviewer_id, review.reviewee_id}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only review participants can dispute")

    existing_open = (
        db.query(Dispute)
        .filter(Dispute.review_id == review.id, Dispute.status.in_([DisputeStatus.open, DisputeStatus.in_review]))
        .first()
    )
    if existing_open:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An open dispute already exists")

    dispute = Dispute(
        review_id=review.id,
        created_by=current_user.id,
        reason=payload.reason,
        reporter_statement=payload.reporter_statement,
        reply_statement=payload.reply_statement,
        status=DisputeStatus.open,
    )
    review.moderation_status = ModerationStatus.in_review

    db.add(dispute)
    db.flush()

    db.add(
        ModerationAction(
            dispute_id=dispute.id,
            review_id=review.id,
            admin_id=None,
            action=ModerationActionType.mark_in_review,
            notes="Review marked in_review by dispute creation",
        )
    )

    audit(db, current_user.id, "create_dispute", "dispute", dispute.id, {"review_id": review.id})
    db.commit()

    return DisputeResponse(
        id=dispute.id,
        review_id=dispute.review_id,
        status=dispute.status,
        reason=dispute.reason,
        reporter_statement=dispute.reporter_statement,
        reply_statement=dispute.reply_statement,
        resolution_note=dispute.resolution_note,
        created_at=dispute.created_at,
        resolved_at=dispute.resolved_at,
    )


@router.get("/list", response_model=list[DisputeResponse])
def list_disputes(
    status_filter: DisputeStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    query = db.query(Dispute)
    if status_filter:
        query = query.filter(Dispute.status == status_filter)

    disputes = query.order_by(Dispute.created_at.desc()).all()
    return [
        DisputeResponse(
            id=item.id,
            review_id=item.review_id,
            status=item.status,
            reason=item.reason,
            reporter_statement=item.reporter_statement,
            reply_statement=item.reply_statement,
            resolution_note=item.resolution_note,
            created_at=item.created_at,
            resolved_at=item.resolved_at,
        )
        for item in disputes
    ]


@router.post("/resolve", response_model=DisputeResponse)
def resolve_dispute(
    payload: DisputeResolveRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    dispute = db.query(Dispute).filter(Dispute.id == payload.dispute_id).first()
    if not dispute:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dispute not found")

    review = db.query(Review).filter(Review.id == dispute.review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    dispute.status = payload.outcome
    dispute.resolution_note = payload.resolution_note
    dispute.resolved_by = admin_user.id
    dispute.resolved_at = datetime.now(timezone.utc)

    review.moderation_status = ModerationStatus.active

    db.add(
        ModerationAction(
            dispute_id=dispute.id,
            review_id=review.id,
            admin_id=admin_user.id,
            action=(
                ModerationActionType.resolve_dispute
                if payload.outcome == DisputeStatus.resolved
                else ModerationActionType.reject_dispute
            ),
            notes=payload.resolution_note,
        )
    )

    audit(db, admin_user.id, "resolve_dispute", "dispute", dispute.id, {"outcome": payload.outcome.value})
    db.commit()

    return DisputeResponse(
        id=dispute.id,
        review_id=dispute.review_id,
        status=dispute.status,
        reason=dispute.reason,
        reporter_statement=dispute.reporter_statement,
        reply_statement=dispute.reply_statement,
        resolution_note=dispute.resolution_note,
        created_at=dispute.created_at,
        resolved_at=dispute.resolved_at,
    )
