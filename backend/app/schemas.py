from datetime import date, datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class TimeSlot(str, Enum):
    MORNING = "morning"
    DAY = "day"
    EVENING = "evening"


class ForecastRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90, description="Latitude")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude")
    fish_type: str = Field(..., min_length=2, max_length=64)
    timezone: str = Field(default="auto", description="IANA timezone or 'auto'")
    days: int = Field(default=3, ge=1, le=3)
    country_context: str = Field(default="Казахстан (степная зона)")
    force_refresh: bool = Field(default=False)


class SlotForecast(BaseModel):
    date: date
    slot: TimeSlot
    score: int = Field(..., ge=0, le=10)
    color: str
    summary: str
    best_hours: list[str]
    provider: str
    generated_at: datetime


class ForecastResponse(BaseModel):
    source: str
    location_hash: str
    fish_type: str
    days: int
    slots: list[SlotForecast]


class HealthResponse(BaseModel):
    status: str
    db: str


class SyncPreloadRequest(BaseModel):
    user_id: UUID
    fish_types: list[str] = Field(default_factory=lambda: ["Щука"], min_length=1, max_length=6)
    days: int = Field(default=3, ge=1, le=3)
    timezone: str = Field(default="auto")
    spot_ids: list[UUID] | None = None
    force_refresh: bool = False
    country_context: str = Field(default="Казахстан (степная зона)")


class SyncJobResponse(BaseModel):
    id: UUID
    user_id: UUID
    status: str
    fish_types: list[str]
    days: int
    timezone: str
    spot_ids: list[UUID]
    country_context: str
    force_refresh: bool
    total_targets: int
    processed_targets: int
    success_targets: int
    failed_targets: int
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None


class UserCreate(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    subscription_level: str = Field(default="Free", pattern="^(Free|Pro)$")


class UserResponse(BaseModel):
    id: UUID
    email: str
    subscription_level: str
    created_at: datetime


class SpotCategory(str, Enum):
    PIT = "Яма"
    DROP = "Свал"
    SNAG = "Коряжник"
    PARKING = "Стоянка"
    OTHER = "Другое"


class FishingSpotCreate(BaseModel):
    user_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    description: str | None = Field(default=None, max_length=3000)
    category: SpotCategory = SpotCategory.OTHER
    is_private: bool = True


class FishingSpotResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    latitude: float
    longitude: float
    description: str | None
    category: str | None
    is_private: bool
    created_at: datetime
