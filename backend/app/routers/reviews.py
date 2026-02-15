from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.rate_limit import rate_limit
from app.deps import get_current_user, get_db
from app.models import BlindStatus, ModerationStatus, Review, ReviewAttribute, User, VisibilityLevel
from app.schemas import (
    PublicProfileResponse,
    ReviewCreateRequest,
    ReviewCreateResponse,
    ReviewStatusItem,
    ReviewStatusResponse,
    UserSafeProfile,
)
from app.services.business import (
    audit,
    coexistence_window,
    compute_public_profile,
    publish_due_reviews,
    publish_pair_if_ready,
)

router = APIRouter(prefix="/reviews", tags=["reviews"], dependencies=[Depends(rate_limit)])


@router.post("/create", response_model=ReviewCreateResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.reviewee_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Self-review is not allowed")

    existing = (
        db.query(Review)
        .filter(
            Review.household_id == payload.household_id,
            Review.reviewer_id == current_user.id,
            Review.reviewee_id == payload.reviewee_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Review already exists for this coexistence")

    coexistence_start, coexistence_end = coexistence_window(
        db, payload.household_id, current_user.id, payload.reviewee_id
    )

    review = Review(
        household_id=payload.household_id,
        reviewer_id=current_user.id,
        reviewee_id=payload.reviewee_id,
        coexistence_start=coexistence_start,
        coexistence_end=coexistence_end,
        score_overall=payload.score_overall,
        comment_tags=payload.tags,
        comment_text=payload.comment_text,
        blind_status=BlindStatus.pending,
        embargo_until=coexistence_end + timedelta(days=14),
    )
    db.add(review)
    db.flush()

    for item in payload.attributes:
        db.add(ReviewAttribute(review_id=review.id, attribute=item.attribute, score=item.score))

    publish_pair_if_ready(db, payload.household_id, current_user.id, payload.reviewee_id)
    audit(db, current_user.id, "create_review", "review", review.id, {"reviewee_id": payload.reviewee_id})
    db.commit()

    return ReviewCreateResponse(
        review_id=review.id,
        blind_status=review.blind_status.value,
        embargo_until=review.embargo_until,
    )


@router.get("/status", response_model=ReviewStatusResponse)
def review_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    publish_due_reviews(db)
    db.commit()

    reviews = (
        db.query(Review)
        .filter((Review.reviewer_id == current_user.id) | (Review.reviewee_id == current_user.id))
        .order_by(Review.created_at.desc())
        .all()
    )

    items = []
    for review in reviews:
        direction = "authored" if review.reviewer_id == current_user.id else "received"
        visible = review.blind_status == BlindStatus.published and review.moderation_status == ModerationStatus.active
        items.append(
            ReviewStatusItem(
                review_id=review.id,
                direction=direction,
                blind_status=review.blind_status.value,
                moderation_status=review.moderation_status.value,
                visible=visible,
                published_at=review.published_at,
            )
        )
    return ReviewStatusResponse(items=items)


@router.get("/public-profile/{user_id}", response_model=PublicProfileResponse)
def public_profile(user_id: str, db: Session = Depends(get_db)):
    publish_due_reviews(db)
    db.commit()

    user = db.query(User).filter(User.id == user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.visibility == VisibilityLevel.private:
        return PublicProfileResponse(
            user=UserSafeProfile(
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
            ),
            recent_reviews=[],
        )

    reputation_score, breakdown, review_count = compute_public_profile(db, user_id)

    visible_reviews = (
        db.query(Review)
        .options(joinedload(Review.attributes))
        .filter(
            Review.reviewee_id == user_id,
            Review.blind_status == BlindStatus.published,
            Review.moderation_status == ModerationStatus.active,
        )
        .order_by(Review.published_at.desc())
        .limit(10)
        .all()
    )

    recent_reviews = [
        {
            "review_id": r.id,
            "score_overall": r.score_overall,
            "tags": r.comment_tags or [],
            "comment_text": r.comment_text,
            "attributes": {a.attribute.value: a.score for a in r.attributes},
            "published_at": r.published_at,
        }
        for r in visible_reviews
    ]

    return PublicProfileResponse(
        user=UserSafeProfile(
            id=user.id,
            display_name=user.display_name,
            visibility=user.visibility,
            reputation_score=reputation_score,
            review_count=review_count,
            attribute_breakdown=breakdown,
        ),
        recent_reviews=recent_reviews,
    )
