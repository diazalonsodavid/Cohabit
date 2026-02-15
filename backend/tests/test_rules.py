from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.db import Base
from app.deps import get_db
from app.main import app
from app.models import (
    BlindStatus,
    Household,
    HouseholdMember,
    HouseholdStatus,
    MemberRole,
    MembershipStatus,
    User,
)


def setup_test_db():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(bind=engine)
    return TestingSessionLocal


def build_client(session_local):
    def override_get_db():
        db = session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def auth_header(user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


def create_user(db, email: str, display_name: str) -> User:
    user = User(
        email=email,
        password_hash=hash_password("S3gura123"),
        full_name=display_name,
        display_name=display_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def seed_household(db, owner: User, member: User, end_days_ago: int = 2) -> Household:
    now = datetime.now(timezone.utc)
    end = now - timedelta(days=end_days_ago)
    start = end - timedelta(days=30)

    household = Household(
        name="Piso test",
        created_by=owner.id,
        invite_code="TESTCODE",
        status=HouseholdStatus.closed,
        closed_at=end,
        created_at=start,
    )
    db.add(household)
    db.flush()

    db.add(
        HouseholdMember(
            household_id=household.id,
            user_id=owner.id,
            role=MemberRole.owner,
            status=MembershipStatus.left,
            invited_by=owner.id,
            joined_at=start,
            left_at=end,
        )
    )
    db.add(
        HouseholdMember(
            household_id=household.id,
            user_id=member.id,
            role=MemberRole.member,
            status=MembershipStatus.left,
            invited_by=owner.id,
            joined_at=start,
            left_at=end,
        )
    )
    db.commit()
    db.refresh(household)
    return household


def review_payload(household_id: str, reviewee_id: str):
    return {
        "household_id": household_id,
        "reviewee_id": reviewee_id,
        "score_overall": 80,
        "tags": ["responsable"],
        "comment_text": "Convivencia correcta",
        "attributes": [
            {"attribute": "payments", "score": 90},
            {"attribute": "cleanliness", "score": 70},
            {"attribute": "noise", "score": 75},
            {"attribute": "rules", "score": 80},
            {"attribute": "communication", "score": 85},
        ],
    }


def test_review_requires_verified_membership():
    SessionLocal = setup_test_db()
    client = build_client(SessionLocal)
    db = SessionLocal()
    user_a = create_user(db, "a@example.com", "A")
    user_b = create_user(db, "b@example.com", "B")

    response = client.post(
        "/api/v1/reviews/create",
        json=review_payload("missing-household", user_b.id),
        headers=auth_header(user_a.id),
    )

    assert response.status_code in (403, 404)
    app.dependency_overrides = {}


def test_double_blind_publishes_when_both_submit():
    SessionLocal = setup_test_db()
    client = build_client(SessionLocal)
    db = SessionLocal()
    user_a = create_user(db, "a2@example.com", "A2")
    user_b = create_user(db, "b2@example.com", "B2")
    household = seed_household(db, user_a, user_b, end_days_ago=1)

    first = client.post(
        "/api/v1/reviews/create",
        json=review_payload(household.id, user_b.id),
        headers=auth_header(user_a.id),
    )
    assert first.status_code == 201
    assert first.json()["blind_status"] == "pending"

    second = client.post(
        "/api/v1/reviews/create",
        json=review_payload(household.id, user_a.id),
        headers=auth_header(user_b.id),
    )
    assert second.status_code == 201

    status_a = client.get("/api/v1/reviews/status", headers=auth_header(user_a.id))
    assert status_a.status_code == 200
    authored = [item for item in status_a.json()["items"] if item["direction"] == "authored"]
    assert authored[0]["blind_status"] == BlindStatus.published.value
    assert authored[0]["visible"] is True
    app.dependency_overrides = {}


def test_blind_review_publishes_after_14_days_window():
    SessionLocal = setup_test_db()
    client = build_client(SessionLocal)
    db = SessionLocal()
    user_a = create_user(db, "a3@example.com", "A3")
    user_b = create_user(db, "b3@example.com", "B3")
    household = seed_household(db, user_a, user_b, end_days_ago=20)

    create = client.post(
        "/api/v1/reviews/create",
        json=review_payload(household.id, user_b.id),
        headers=auth_header(user_a.id),
    )
    assert create.status_code == 201
    assert create.json()["blind_status"] == "pending"

    status_resp = client.get("/api/v1/reviews/status", headers=auth_header(user_a.id))
    assert status_resp.status_code == 200
    authored = [item for item in status_resp.json()["items"] if item["direction"] == "authored"]
    assert authored[0]["blind_status"] == "published"
    assert authored[0]["visible"] is True
    app.dependency_overrides = {}


def test_no_duplicate_review_for_same_pair():
    SessionLocal = setup_test_db()
    client = build_client(SessionLocal)
    db = SessionLocal()
    user_a = create_user(db, "a4@example.com", "A4")
    user_b = create_user(db, "b4@example.com", "B4")
    household = seed_household(db, user_a, user_b, end_days_ago=2)

    first = client.post(
        "/api/v1/reviews/create",
        json=review_payload(household.id, user_b.id),
        headers=auth_header(user_a.id),
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/v1/reviews/create",
        json=review_payload(household.id, user_b.id),
        headers=auth_header(user_a.id),
    )
    assert duplicate.status_code == 409
    app.dependency_overrides = {}
