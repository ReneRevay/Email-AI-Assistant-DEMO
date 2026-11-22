"""Data shapes of contract API-RuleManagement 0.1.1 (spec/contracts/approved/rule-management-api-0.1.1.yaml)."""

from datetime import date
from typing import Annotated, Literal, Union, get_args

from pydantic import BaseModel, Field

NonEmptyText = Annotated[str, Field(min_length=1)]
TimeOfDay = Annotated[str, Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")]
Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
Category = Literal["hotel_information", "opening_hours", "room_price", "event", "service"]
CATEGORIES = get_args(Category)
Version = Annotated[int, Field(ge=1)]


# --- Rule content per category (RuleContent) ---

class HotelInformationContent(BaseModel):
    category: Literal["hotel_information"]
    title: NonEmptyText
    text: NonEmptyText


class OpeningHoursContent(BaseModel):
    category: Literal["opening_hours"]
    appliesTo: NonEmptyText
    days: Annotated[list[Weekday], Field(min_length=1)]
    fromTime: TimeOfDay
    toTime: TimeOfDay


class RoomPriceContent(BaseModel):
    category: Literal["room_price"]
    roomType: NonEmptyText
    basePricePerNightEur: Annotated[float, Field(gt=0)]


class EventContent(BaseModel):
    category: Literal["event"]
    name: NonEmptyText
    startDate: date
    endDate: date
    description: str | None = None


class ServiceContent(BaseModel):
    category: Literal["service"]
    name: NonEmptyText
    description: str | None = None
    available: bool
    hoursOrSeason: str | None = None


RuleContent = Union[HotelInformationContent, OpeningHoursContent, RoomPriceContent, EventContent, ServiceContent]


# --- RuleUpdate: content plus the version that was loaded ---

class HotelInformationUpdate(HotelInformationContent):
    version: Version


class OpeningHoursUpdate(OpeningHoursContent):
    version: Version


class RoomPriceUpdate(RoomPriceContent):
    version: Version


class EventUpdate(EventContent):
    version: Version


class ServiceUpdate(ServiceContent):
    version: Version


RuleUpdate = Union[HotelInformationUpdate, OpeningHoursUpdate, RoomPriceUpdate, EventUpdate, ServiceUpdate]


# --- Rule: content plus metadata ---

class RuleMetadata(BaseModel):
    id: str
    version: int
    lastModifiedBy: str
    lastModifiedAt: str


class HotelInformationRule(RuleMetadata, HotelInformationContent):
    pass


class OpeningHoursRule(RuleMetadata, OpeningHoursContent):
    pass


class RoomPriceRule(RuleMetadata, RoomPriceContent):
    pass


class EventRule(RuleMetadata, EventContent):
    pass


class ServiceRule(RuleMetadata, ServiceContent):
    pass


Rule = Annotated[
    Union[HotelInformationRule, OpeningHoursRule, RoomPriceRule, EventRule, ServiceRule],
    Field(discriminator="category"),
]


# --- Pricing settings, history, sessions ---

class PricingSettings(BaseModel):
    eventPricingWindowDays: int
    maximumEventPriceIncreasePercent: float
    version: int
    lastModifiedBy: str | None
    lastModifiedAt: str | None


class PricingSettingsUpdate(BaseModel):
    eventPricingWindowDays: Annotated[int, Field(ge=0, le=365)]
    maximumEventPriceIncreasePercent: Annotated[float, Field(ge=0, le=100)]
    version: Version


class ChangeHistoryEntry(BaseModel):
    id: str
    changedAt: str
    changedBy: str
    action: Literal["created", "updated", "deleted"]
    ruleId: str
    category: str
    oldValue: dict | None
    newValue: dict | None


class Credentials(BaseModel):
    username: NonEmptyText
    password: NonEmptyText


class Session(BaseModel):
    username: str
    role: Literal["manager", "receptionist"]
