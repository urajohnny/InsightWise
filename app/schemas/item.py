import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Direction = Literal["NE", "NW", "SE", "SW"]


def to_camel(string: str) -> str:
    """Convert snake_case to camelCase."""
    parts = string.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    """Base model that accepts and returns camelCase field names."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


# --- Request schemas ---


class ItemCreate(CamelModel):
    name: str = Field(..., max_length=50)
    postcode: str
    title: str | None = None
    users: list[str]
    start_date: date

    @field_validator("postcode")
    @classmethod
    def validate_postcode(cls, v: str) -> str:
        if not re.match(r"^\d{5}(-\d{4})?$", v):
            raise ValueError("Must be a valid US postcode (e.g. 12345 or 12345-6789)")
        return v

    @field_validator("users")
    @classmethod
    def validate_users(cls, v: list[str]) -> list[str]:
        for name in v:
            if len(name) >= 50:
                raise ValueError(f"Each user name must be less than 50 characters: '{name}'")
        return v

    @field_validator("start_date")
    @classmethod
    def validate_start_date(cls, v: date) -> date:
        today = datetime.now(timezone.utc).date()
        if v < today + timedelta(weeks=1):
            raise ValueError("startDate must be at least 1 week after today")
        return v

    @model_validator(mode="after")
    def name_must_be_in_users(self) -> "ItemCreate":
        if self.name not in self.users:
            raise ValueError("name must be included in the users list")
        return self


class ItemUpdate(CamelModel):
    name: str | None = Field(None, max_length=50)
    title: str | None = None
    users: list[str] | None = None
    start_date: date | None = None

    @field_validator("users")
    @classmethod
    def validate_users(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            for name in v:
                if len(name) >= 50:
                    raise ValueError(
                        f"Each user name must be less than 50 characters: '{name}'"
                    )
        return v

    @field_validator("start_date")
    @classmethod
    def validate_start_date(cls, v: date | None) -> date | None:
        if v is not None:
            today = datetime.now(timezone.utc).date()
            if v < today + timedelta(weeks=1):
                raise ValueError("startDate must be at least 1 week after today")
        return v


# --- Response schemas ---


class ItemResponse(CamelModel):
    id: int
    name: str
    postcode: str
    latitude: float | None = None
    longitude: float | None = None
    direction_from_new_york: Direction | None = None
    title: str | None = None
    users: list[str]
    start_date: date
    created_at: datetime

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    @field_validator("users", mode="before")
    @classmethod
    def deserialise_users(cls, v: Any) -> list[str]:
        """Handle both JSON string (from DB) and list (from dict)."""
        if isinstance(v, str):
            import json

            return json.loads(v)
        return v
