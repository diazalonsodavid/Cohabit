import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def uuid_str() -> str:
    return str(uuid.uuid4())


class IncomeRange(str, enum.Enum):
    undisclosed = "undisclosed"
    low = "low"
    medium = "medium"
    high = "high"


class VisibilityLevel(str, enum.Enum):
    public = "public"
    private = "private"


class HouseholdStatus(str, enum.Enum):
    active = "active"
    closed = "closed"


class MemberRole(str, enum.Enum):
    owner = "owner"
    member = "member"


class MembershipStatus(str, enum.Enum):
    invited = "invited"
    accepted = "accepted"
    declined = "declined"
    left = "left"


class BlindStatus(str, enum.Enum):
    pending = "pending"
    published = "published"


class ReviewAttributeName(str, enum.Enum):
    payments = "payments"
    cleanliness = "cleanliness"
    noise = "noise"
    rules = "rules"
    communication = "communication"


class ModerationStatus(str, enum.Enum):
    active = "active"
    in_review = "in_review"


class DisputeStatus(str, enum.Enum):
    open = "open"
    in_review = "in_review"
    resolved = "resolved"
    rejected = "rejected"


class ModerationActionType(str, enum.Enum):
    mark_in_review = "mark_in_review"
    resolve_dispute = "resolve_dispute"
    reject_dispute = "reject_dispute"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(60), nullable=False)
    income_range: Mapped[IncomeRange] = mapped_column(
        Enum(IncomeRange, native_enum=False), default=IncomeRange.undisclosed, nullable=False
    )
    visibility: Mapped[VisibilityLevel] = mapped_column(
        Enum(VisibilityLevel, native_enum=False), default=VisibilityLevel.public, nullable=False
    )
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Household(Base):
    __tablename__ = "households"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    invite_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    status: Mapped[HouseholdStatus] = mapped_column(
        Enum(HouseholdStatus, native_enum=False), default=HouseholdStatus.active, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    members = relationship("HouseholdMember", back_populates="household", cascade="all, delete-orphan")


class HouseholdMember(Base):
    __tablename__ = "household_members"
    __table_args__ = (UniqueConstraint("household_id", "user_id", name="uq_household_member"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    household_id: Mapped[str] = mapped_column(String(36), ForeignKey("households.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    role: Mapped[MemberRole] = mapped_column(Enum(MemberRole, native_enum=False), default=MemberRole.member)
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(MembershipStatus, native_enum=False), default=MembershipStatus.invited, nullable=False
    )
    invited_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    invited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    household = relationship("Household", back_populates="members")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("household_id", "reviewer_id", "reviewee_id", name="uq_review_once_per_pair"),
        CheckConstraint("score_overall >= 0 AND score_overall <= 100", name="ck_review_score"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    household_id: Mapped[str] = mapped_column(String(36), ForeignKey("households.id"), nullable=False)
    reviewer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    reviewee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    coexistence_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    coexistence_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    score_overall: Mapped[int] = mapped_column(Integer, nullable=False)
    comment_tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    comment_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    blind_status: Mapped[BlindStatus] = mapped_column(
        Enum(BlindStatus, native_enum=False), default=BlindStatus.pending, nullable=False
    )
    embargo_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    moderation_status: Mapped[ModerationStatus] = mapped_column(
        Enum(ModerationStatus, native_enum=False), default=ModerationStatus.active, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)

    attributes = relationship("ReviewAttribute", back_populates="review", cascade="all, delete-orphan")


class ReviewAttribute(Base):
    __tablename__ = "review_attributes"
    __table_args__ = (
        UniqueConstraint("review_id", "attribute", name="uq_review_attribute"),
        CheckConstraint("score >= 0 AND score <= 100", name="ck_review_attribute_score"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    review_id: Mapped[str] = mapped_column(String(36), ForeignKey("reviews.id"), nullable=False)
    attribute: Mapped[ReviewAttributeName] = mapped_column(
        Enum(ReviewAttributeName, native_enum=False), nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)

    review = relationship("Review", back_populates="attributes")


class Dispute(Base):
    __tablename__ = "disputes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    review_id: Mapped[str] = mapped_column(String(36), ForeignKey("reviews.id"), nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(120), nullable=False)
    reporter_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    reply_statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[DisputeStatus] = mapped_column(
        Enum(DisputeStatus, native_enum=False), default=DisputeStatus.open, nullable=False
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ModerationAction(Base):
    __tablename__ = "moderation_actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    dispute_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("disputes.id"), nullable=True)
    review_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("reviews.id"), nullable=True)
    admin_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    action: Mapped[ModerationActionType] = mapped_column(
        Enum(ModerationActionType, native_enum=False), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(80), nullable=False)
    meta: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
