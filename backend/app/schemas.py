from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models import DisputeStatus, IncomeRange, ReviewAttributeName, VisibilityLevel


class AuthRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=2, max_length=120)
    display_name: str = Field(min_length=2, max_length=60)
    income_range: IncomeRange = IncomeRange.undisclosed

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "ana@example.com",
                "password": "S3gura123",
                "full_name": "Ana Torres",
                "display_name": "Ana",
                "income_range": "medium",
            }
        }
    }


class AuthLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    model_config = {"json_schema_extra": {"example": {"email": "ana@example.com", "password": "S3gura123"}}}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    }


class UserSafeProfile(BaseModel):
    id: str
    display_name: str
    visibility: VisibilityLevel
    reputation_score: float | None
    review_count: int
    attribute_breakdown: dict[str, float]

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "8fd6b8b8-3d0d-4c11-8541-2c2a3a7f8c3f",
                "display_name": "Mario",
                "visibility": "public",
                "reputation_score": 84.2,
                "review_count": 12,
                "attribute_breakdown": {
                    "payments": 90.0,
                    "cleanliness": 78.5,
                    "noise": 82.0,
                    "rules": 85.0,
                    "communication": 86.3,
                },
            }
        }
    }


class UserMeResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    display_name: str
    income_range: IncomeRange
    visibility: VisibilityLevel
    created_at: datetime

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6",
                "email": "ana@example.com",
                "full_name": "Ana Torres",
                "display_name": "Ana",
                "income_range": "medium",
                "visibility": "public",
                "created_at": "2026-02-15T11:20:00Z",
            }
        }
    }


class UpdateMeRequest(BaseModel):
    visibility: VisibilityLevel


class HouseholdCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=120)

    model_config = {"json_schema_extra": {"example": {"name": "Piso de Lavapiés"}}}


class HouseholdInviteRequest(BaseModel):
    household_id: str
    email: EmailStr

    model_config = {
        "json_schema_extra": {"example": {"household_id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6", "email": "mario@example.com"}}
    }


class HouseholdAcceptRequest(BaseModel):
    invite_code: str = Field(min_length=6, max_length=16)

    model_config = {"json_schema_extra": {"example": {"invite_code": "A1B2C3D4"}}}


class HouseholdActionResponse(BaseModel):
    household_id: str
    status: str
    message: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "household_id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6",
                "status": "active",
                "message": "Invite code: A1B2C3D4",
            }
        }
    }


class ReviewAttributeInput(BaseModel):
    attribute: ReviewAttributeName
    score: int = Field(ge=0, le=100)


class ReviewCreateRequest(BaseModel):
    household_id: str
    reviewee_id: str
    score_overall: int = Field(ge=0, le=100)
    tags: list[str] = Field(default_factory=list, max_length=5)
    comment_text: str | None = Field(default=None, max_length=300)
    attributes: list[ReviewAttributeInput]

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        if any(len(tag) > 30 for tag in value):
            raise ValueError("Each tag must be <= 30 chars")
        return value

    @model_validator(mode="after")
    def validate_attributes(self) -> "ReviewCreateRequest":
        names = [item.attribute for item in self.attributes]
        expected = set(ReviewAttributeName)
        if set(names) != expected or len(names) != len(expected):
            raise ValueError("Attributes must include exactly: payments, cleanliness, noise, rules, communication")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "household_id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6",
                "reviewee_id": "8fd6b8b8-3d0d-4c11-8541-2c2a3a7f8c3f",
                "score_overall": 83,
                "tags": ["puntual", "respetuoso"],
                "comment_text": "Buena convivencia y comunicación clara.",
                "attributes": [
                    {"attribute": "payments", "score": 90},
                    {"attribute": "cleanliness", "score": 75},
                    {"attribute": "noise", "score": 80},
                    {"attribute": "rules", "score": 85},
                    {"attribute": "communication", "score": 88},
                ],
            }
        }
    }


class ReviewCreateResponse(BaseModel):
    review_id: str
    blind_status: str
    embargo_until: datetime

    model_config = {
        "json_schema_extra": {
            "example": {
                "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
                "blind_status": "pending",
                "embargo_until": "2026-03-01T09:00:00Z",
            }
        }
    }


class ReviewStatusItem(BaseModel):
    review_id: str
    direction: str
    blind_status: str
    moderation_status: str
    visible: bool
    published_at: datetime | None


class ReviewStatusResponse(BaseModel):
    items: list[ReviewStatusItem]

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
                        "direction": "authored",
                        "blind_status": "published",
                        "moderation_status": "active",
                        "visible": True,
                        "published_at": "2026-02-15T10:30:00Z",
                    }
                ]
            }
        }
    }


class PublicProfileResponse(BaseModel):
    user: UserSafeProfile
    recent_reviews: list[dict[str, Any]]

    model_config = {
        "json_schema_extra": {
            "example": {
                "user": UserSafeProfile.model_config["json_schema_extra"]["example"],
                "recent_reviews": [
                    {
                        "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
                        "score_overall": 83,
                        "tags": ["puntual", "respetuoso"],
                        "comment_text": "Buena convivencia y comunicación clara.",
                        "attributes": {
                            "payments": 90,
                            "cleanliness": 75,
                            "noise": 80,
                            "rules": 85,
                            "communication": 88,
                        },
                        "published_at": "2026-02-15T10:30:00Z",
                    }
                ],
            }
        }
    }


class DisputeCreateRequest(BaseModel):
    review_id: str
    reason: str = Field(min_length=4, max_length=120)
    reporter_statement: str | None = Field(default=None, max_length=1000)
    reply_statement: str | None = Field(default=None, max_length=1000)

    model_config = {
        "json_schema_extra": {
            "example": {
                "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
                "reason": "contenido ofensivo",
                "reporter_statement": "Incluye información falsa.",
                "reply_statement": "Mi versión: siempre pagué a tiempo.",
            }
        }
    }


class DisputeResolveRequest(BaseModel):
    dispute_id: str
    outcome: DisputeStatus
    resolution_note: str = Field(min_length=3, max_length=1000)

    @field_validator("outcome")
    @classmethod
    def valid_outcome(cls, value: DisputeStatus) -> DisputeStatus:
        if value not in {DisputeStatus.resolved, DisputeStatus.rejected}:
            raise ValueError("Outcome must be resolved or rejected")
        return value


class DisputeResponse(BaseModel):
    id: str
    review_id: str
    status: DisputeStatus
    reason: str
    reporter_statement: str | None
    reply_statement: str | None
    resolution_note: str | None
    created_at: datetime
    resolved_at: datetime | None

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "7a5ed86f-262f-46db-bf36-2869d0b6d1fd",
                "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
                "status": "open",
                "reason": "contenido ofensivo",
                "reporter_statement": "Incluye información falsa.",
                "reply_statement": "Mi versión: siempre pagué a tiempo.",
                "resolution_note": None,
                "created_at": "2026-02-15T12:30:00Z",
                "resolved_at": None,
            }
        }
    }


class UserExportResponse(BaseModel):
    user: dict[str, Any]
    households: list[dict[str, Any]]
    reviews_authored: list[dict[str, Any]]
    reviews_received: list[dict[str, Any]]
    disputes: list[dict[str, Any]]

    model_config = {
        "json_schema_extra": {
            "example": {
                "user": {"id": "user-id", "email": "ana@example.com"},
                "households": [],
                "reviews_authored": [],
                "reviews_received": [],
                "disputes": [],
            }
        }
    }
