import secrets
import string
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    BlindStatus,
    Household,
    HouseholdMember,
    HouseholdStatus,
    ModerationStatus,
    MembershipStatus,
    Review,
    ReviewAttribute,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_invite_code(length: int = 8) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def audit(db: Session, actor_user_id: str | None, action: str, entity_type: str, entity_id: str, meta: dict | None = None) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            meta=meta,
        )
    )


def membership_for_user(db: Session, household_id: str, user_id: str) -> HouseholdMember | None:
    return (
        db.query(HouseholdMember)
        .filter(
            HouseholdMember.household_id == household_id,
            HouseholdMember.user_id == user_id,
            HouseholdMember.status.in_([MembershipStatus.accepted, MembershipStatus.left]),
        )
        .first()
    )


def _effective_end(member: HouseholdMember, household: Household) -> datetime | None:
    if member.left_at is not None:
        return member.left_at
    return household.closed_at


def coexistence_window(
    db: Session, household_id: str, reviewer_id: str, reviewee_id: str
) -> tuple[datetime, datetime]:
    household = db.query(Household).filter(Household.id == household_id).first()
    if not household:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Household not found")

    reviewer_member = membership_for_user(db, household_id, reviewer_id)
    reviewee_member = membership_for_user(db, household_id, reviewee_id)

    if not reviewer_member or not reviewee_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Both users must have verified membership in this household",
        )

    if reviewer_member.joined_at is None or reviewee_member.joined_at is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Membership not verified")

    start = max(reviewer_member.joined_at, reviewee_member.joined_at)
    end_reviewer = _effective_end(reviewer_member, household)
    end_reviewee = _effective_end(reviewee_member, household)

    if end_reviewer is None or end_reviewee is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review only allowed after coexistence has ended",
        )

    end = min(end_reviewer, end_reviewee)
    if end <= start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid coexistence period between both users",
        )

    if end > utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review only allowed after coexistence has ended",
        )

    return start, end


def publish_pair_if_ready(db: Session, household_id: str, user_a: str, user_b: str) -> None:
    now = utcnow()

    first = (
        db.query(Review)
        .filter(
            Review.household_id == household_id,
            Review.reviewer_id == user_a,
            Review.reviewee_id == user_b,
        )
        .first()
    )
    second = (
        db.query(Review)
        .filter(
            Review.household_id == household_id,
            Review.reviewer_id == user_b,
            Review.reviewee_id == user_a,
        )
        .first()
    )

    if first and second:
        for review in [first, second]:
            if review.blind_status != BlindStatus.published:
                review.blind_status = BlindStatus.published
                review.published_at = now


def publish_due_reviews(db: Session) -> None:
    now = utcnow()
    due = (
        db.query(Review)
        .filter(Review.blind_status == BlindStatus.pending, Review.embargo_until <= now)
        .all()
    )
    for review in due:
        review.blind_status = BlindStatus.published
        review.published_at = now


def compute_public_profile(db: Session, user_id: str) -> tuple[float | None, dict[str, float], int]:
    visible_reviews = (
        db.query(Review)
        .filter(
            Review.reviewee_id == user_id,
            Review.blind_status == BlindStatus.published,
            Review.moderation_status == ModerationStatus.active,
        )
        .all()
    )

    if not visible_reviews:
        return None, {k: 0.0 for k in ["payments", "cleanliness", "noise", "rules", "communication"]}, 0

    avg_score = sum(r.score_overall for r in visible_reviews) / len(visible_reviews)
    review_ids = [r.id for r in visible_reviews]

    breakdown_rows = (
        db.query(ReviewAttribute.attribute, func.avg(ReviewAttribute.score))
        .filter(ReviewAttribute.review_id.in_(review_ids))
        .group_by(ReviewAttribute.attribute)
        .all()
    )
    breakdown = {k: 0.0 for k in ["payments", "cleanliness", "noise", "rules", "communication"]}
    for attribute, avg in breakdown_rows:
        key = attribute.value if hasattr(attribute, "value") else str(attribute)
        breakdown[key] = round(float(avg), 2)

    return round(avg_score, 2), breakdown, len(visible_reviews)


def ensure_household_is_active(household: Household) -> None:
    if household.status != HouseholdStatus.active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Household is closed")
