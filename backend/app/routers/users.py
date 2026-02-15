from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.deps import get_current_user, get_db
from app.models import (
    Dispute,
    HouseholdMember,
    Review,
    User,
    VisibilityLevel,
)
from app.schemas import (
    UpdateMeRequest,
    UserExportResponse,
    UserMeResponse,
    UserSafeProfile,
)
from app.services.business import audit, compute_public_profile, publish_due_reviews

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(rate_limit)])


@router.get("/me", response_model=UserMeResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserMeResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        display_name=current_user.display_name,
        income_range=current_user.income_range,
        visibility=current_user.visibility,
        created_at=current_user.created_at,
    )


@router.patch("/me", response_model=UserMeResponse)
def update_me(
    payload: UpdateMeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    current_user.visibility = payload.visibility
    audit(db, current_user.id, "update_visibility", "user", current_user.id, {"visibility": payload.visibility.value})
    db.commit()
    db.refresh(current_user)

    return UserMeResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        display_name=current_user.display_name,
        income_range=current_user.income_range,
        visibility=current_user.visibility,
        created_at=current_user.created_at,
    )


@router.get("/profile/{user_id}", response_model=UserSafeProfile)
def get_public_profile(user_id: str, db: Session = Depends(get_db)):
    publish_due_reviews(db)
    db.commit()

    user = db.query(User).filter(User.id == user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.visibility == VisibilityLevel.private:
        return UserSafeProfile(
            id=user.id,
            display_name=user.display_name,
            visibility=user.visibility,
            reputation_score=None,
            review_count=0,
            attribute_breakdown={
                "payments": 0.0,
                "cleanliness": 0.0,
                "noise": 0.0,
                "rules": 0.0,
                "communication": 0.0,
            },
        )

    score, breakdown, count = compute_public_profile(db, user_id)
    return UserSafeProfile(
        id=user.id,
        display_name=user.display_name,
        visibility=user.visibility,
        reputation_score=score,
        review_count=count,
        attribute_breakdown=breakdown,
    )


@router.get("/export", response_model=UserExportResponse)
def export_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    memberships = db.query(HouseholdMember).filter(HouseholdMember.user_id == current_user.id).all()
    authored = db.query(Review).filter(Review.reviewer_id == current_user.id).all()
    received = db.query(Review).filter(Review.reviewee_id == current_user.id).all()
    disputes = db.query(Dispute).filter(Dispute.created_by == current_user.id).all()

    audit(db, current_user.id, "export_account", "user", current_user.id)
    db.commit()

    return UserExportResponse(
        user={
            "id": current_user.id,
            "email": current_user.email,
            "display_name": current_user.display_name,
            "visibility": current_user.visibility.value,
            "created_at": current_user.created_at.isoformat(),
        },
        households=[
            {
                "household_id": m.household_id,
                "role": m.role.value,
                "status": m.status.value,
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
                "left_at": m.left_at.isoformat() if m.left_at else None,
            }
            for m in memberships
        ],
        reviews_authored=[
            {
                "review_id": r.id,
                "household_id": r.household_id,
                "reviewee_id": r.reviewee_id,
                "score_overall": r.score_overall,
                "blind_status": r.blind_status.value,
                "moderation_status": r.moderation_status.value,
                "published_at": r.published_at.isoformat() if r.published_at else None,
            }
            for r in authored
        ],
        reviews_received=[
            {
                "review_id": r.id,
                "household_id": r.household_id,
                "reviewer_id": r.reviewer_id,
                "score_overall": r.score_overall,
                "blind_status": r.blind_status.value,
                "moderation_status": r.moderation_status.value,
                "published_at": r.published_at.isoformat() if r.published_at else None,
            }
            for r in received
        ],
        disputes=[
            {
                "dispute_id": d.id,
                "review_id": d.review_id,
                "status": d.status.value,
                "reason": d.reason,
                "resolution_note": d.resolution_note,
            }
            for d in disputes
        ],
    )


@router.delete("/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    current_user.deleted_at = now
    current_user.email = f"deleted+{current_user.id}@deleted.local"
    current_user.full_name = "Deleted user"
    current_user.display_name = "Usuario eliminado"

    audit(db, current_user.id, "delete_account", "user", current_user.id)
    db.commit()
    return None
