"""Pydantic model for incident-manager records."""

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from packages.shared.incidents import BRANCHES, CATEGORIES, ORIGINS, STATUSES


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Incident(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: str
    status: str = "open"
    origin: str
    branch: str
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)

    @field_validator("title", "description")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("field must not be blank")
        return value

    @field_validator("category")
    @classmethod
    def valid_category(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError("unsupported category")
        return value

    @field_validator("status")
    @classmethod
    def valid_status(cls, value: str) -> str:
        if value not in STATUSES:
            raise ValueError("unsupported status")
        return value

    @field_validator("origin")
    @classmethod
    def valid_origin(cls, value: str) -> str:
        if value not in ORIGINS:
            raise ValueError("unsupported origin")
        return value

    @field_validator("branch")
    @classmethod
    def valid_branch(cls, value: str) -> str:
        if value not in BRANCHES:
            raise ValueError("unsupported branch")
        return value
