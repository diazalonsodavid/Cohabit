from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.rate_limit import rate_limit
from app.deps import get_current_user, get_db
from app.models import (
    Household,
    HouseholdMember,
    HouseholdStatus,
    MemberRole,
    MembershipStatus,
    User,
)
from app.schemas import (
    HouseholdAcceptRequest,
    HouseholdActionResponse,
    HouseholdCreateRequest,
    HouseholdInviteRequest,
)
from app.services.business import audit, ensure_household_is_active, generate_invite_code, utcnow

router = APIRouter(prefix="/households", tags=["households"], dependencies=[Depends(rate_limit)])


@router.post("/create", response_model=HouseholdActionResponse, status_code=status.HTTP_201_CREATED)
def create_household(
    payload: HouseholdCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invite_code = generate_invite_code()
    while db.query(Household).filter(Household.invite_code == invite_code).first():
        invite_code = generate_invite_code()

    household = Household(name=payload.name, created_by=current_user.id, invite_code=invite_code)
    db.add(household)
    db.flush()

    membership = HouseholdMember(
        household_id=household.id,
        user_id=current_user.id,
        role=MemberRole.owner,
        status=MembershipStatus.accepted,
        invited_by=current_user.id,
        joined_at=utcnow(),
    )
    db.add(membership)
    audit(db, current_user.id, "create_household", "household", household.id, {"name": household.name})
    db.commit()

    return HouseholdActionResponse(household_id=household.id, status="active", message=f"Invite code: {invite_code}")


@router.post("/invite", response_model=HouseholdActionResponse)
def invite_member(
    payload: HouseholdInviteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    household = db.query(Household).filter(Household.id == payload.household_id).first()
    if not household:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Household not found")
    ensure_household_is_active(household)

    actor_membership = (
        db.query(HouseholdMember)
        .filter(
            HouseholdMember.household_id == household.id,
            HouseholdMember.user_id == current_user.id,
            HouseholdMember.role == MemberRole.owner,
            HouseholdMember.status == MembershipStatus.accepted,
        )
        .first()
    )
    if not actor_membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can invite")

    target_user = db.query(User).filter(User.email == payload.email, User.deleted_at.is_(None)).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")

    existing = (
        db.query(HouseholdMember)
        .filter(HouseholdMember.household_id == household.id, HouseholdMember.user_id == target_user.id)
        .first()
    )
    if existing and existing.status in [MembershipStatus.accepted, MembershipStatus.invited]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already invited or accepted")

    if existing:
        existing.status = MembershipStatus.invited
        existing.invited_by = current_user.id
        existing.invited_at = utcnow()
        existing.left_at = None
    else:
        db.add(
            HouseholdMember(
                household_id=household.id,
                user_id=target_user.id,
                status=MembershipStatus.invited,
                invited_by=current_user.id,
            )
        )

    audit(db, current_user.id, "invite_member", "household", household.id, {"target_user_id": target_user.id})
    db.commit()
    return HouseholdActionResponse(household_id=household.id, status="invited", message="Invitation created")


@router.post("/accept", response_model=HouseholdActionResponse)
def accept_invite(
    payload: HouseholdAcceptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    household = db.query(Household).filter(Household.invite_code == payload.invite_code).first()
    if not household:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invite code")
    ensure_household_is_active(household)

    membership = (
        db.query(HouseholdMember)
        .filter(
            HouseholdMember.household_id == household.id,
            HouseholdMember.user_id == current_user.id,
            HouseholdMember.status == MembershipStatus.invited,
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No invitation pending for this user")

    membership.status = MembershipStatus.accepted
    membership.joined_at = utcnow()
    audit(db, current_user.id, "accept_household_invite", "household", household.id)
    db.commit()

    return HouseholdActionResponse(household_id=household.id, status="accepted", message="Joined household")


@router.post("/leave", response_model=HouseholdActionResponse)
def leave_household(
    household_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    household = db.query(Household).filter(Household.id == household_id).first()
    if not household:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Household not found")

    membership = (
        db.query(HouseholdMember)
        .filter(
            HouseholdMember.household_id == household.id,
            HouseholdMember.user_id == current_user.id,
            HouseholdMember.status == MembershipStatus.accepted,
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not an active member")

    membership.status = MembershipStatus.left
    membership.left_at = utcnow()
    audit(db, current_user.id, "leave_household", "household", household.id)
    db.commit()

    return HouseholdActionResponse(household_id=household.id, status="left", message="Left household")


@router.post("/close", response_model=HouseholdActionResponse)
def close_household(
    household_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    household = db.query(Household).filter(Household.id == household_id).first()
    if not household:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Household not found")
    ensure_household_is_active(household)

    owner = (
        db.query(HouseholdMember)
        .filter(
            HouseholdMember.household_id == household.id,
            HouseholdMember.user_id == current_user.id,
            HouseholdMember.role == MemberRole.owner,
            HouseholdMember.status == MembershipStatus.accepted,
        )
        .first()
    )
    if not owner:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can close household")

    closed_at = utcnow()
    household.status = HouseholdStatus.closed
    household.closed_at = closed_at

    active_members = (
        db.query(HouseholdMember)
        .filter(HouseholdMember.household_id == household.id, HouseholdMember.status == MembershipStatus.accepted)
        .all()
    )
    for member in active_members:
        member.status = MembershipStatus.left
        member.left_at = closed_at

    audit(db, current_user.id, "close_household", "household", household.id)
    db.commit()
    return HouseholdActionResponse(household_id=household.id, status="closed", message="Household closed")
