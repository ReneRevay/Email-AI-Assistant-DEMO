"""Updated Rules Validator (AC-UpdatedRulesValidator).

Checks changed rules and pricing settings against the business rules and names the rule that is broken.
Shape checks (types, ranges) come from the contract schema; their errors are mapped to business rules here too.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class FieldError:
    field: str
    message: str
    business_rule: str | None


REQUIRED_TEXT = {
    "hotel_information": ["title", "text"],
    "opening_hours": ["appliesTo"],
    "room_price": ["roomType"],
    "event": ["name"],
    "service": ["name"],
}

MESSAGES = {
    "BR-001": "This field is required.",
    "BR-002": "The base price must be a number greater than 0.",
    "BR-003": "The maximum event price increase must be between 0 and 100 percent.",
    "BR-004": "The end date must not be before the start date.",
    "BR-005": "Availability must be either available or not available.",
    "BR-006": "A base price for this room type already exists.",
    "BR-013": "The event pricing window must be a whole number of days from 0 to 365.",
    "BR-015": "The category of a rule cannot change; delete the rule and create a new one instead.",
}

FIELD_RULES = {
    "basePricePerNightEur": "BR-002",
    "maximumEventPriceIncreasePercent": "BR-003",
    "available": "BR-005",
    "eventPricingWindowDays": "BR-013",
}


def validate_rule(content: dict, rules: list[dict], current: dict | None = None) -> list[FieldError]:
    """Business checks of a rule's content against the stored rules; `current` is the rule being changed."""
    errors = []
    category = content["category"]
    if current is not None and category != current["category"]:
        return [_error("category", "BR-015")]
    for field in REQUIRED_TEXT[category]:
        if not str(content.get(field, "")).strip():
            errors.append(_error(field, "BR-001"))
    if category == "event" and content["endDate"] < content["startDate"]:
        errors.append(_error("endDate", "BR-004"))
    if category == "opening_hours" and len(set(content["days"])) != len(content["days"]):
        errors.append(FieldError("days", "Each day may be listed only once.", None))
    if category == "room_price":
        room_type = content["roomType"].strip().casefold()
        current_id = current["id"] if current else None
        if any(rule["category"] == "room_price" and rule["id"] != current_id
               and rule["roomType"].strip().casefold() == room_type for rule in rules):
            errors.append(_error("roomType", "BR-006"))
    return errors


def from_schema_error(field: str, error_type: str, message: str) -> FieldError:
    """Map a contract-schema error to the business rule it breaks."""
    last = field.rsplit(".", 1)[-1]
    business_rule = "BR-001" if error_type == "missing" else FIELD_RULES.get(last)
    if business_rule is None and error_type == "string_too_short":
        business_rule = "BR-001"
    return FieldError(field, MESSAGES.get(business_rule, message), business_rule)


def _error(field: str, business_rule: str) -> FieldError:
    return FieldError(field, MESSAGES[business_rule], business_rule)
