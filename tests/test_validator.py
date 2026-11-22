"""Unit tests of the Updated Rules Validator (validator.py)."""

from rule_config.validator import from_schema_error, validate_rule

SINGLE = {"id": "r1", "category": "room_price", "roomType": "Single", "basePricePerNightEur": 80, "version": 1}


def broken(errors):
    return [error.business_rule for error in errors]


def test_blank_required_text_breaks_br_001():
    assert broken(validate_rule({"category": "hotel_information", "title": "  ", "text": "x"}, [])) == ["BR-001"]


def test_event_ending_before_start_breaks_br_004():
    event = {"category": "event", "name": "Festival", "startDate": "2027-05-04", "endDate": "2027-05-02"}
    assert broken(validate_rule(event, [])) == ["BR-004"]


def test_event_on_one_day_is_valid():
    event = {"category": "event", "name": "Concert", "startDate": "2027-05-04", "endDate": "2027-05-04"}
    assert validate_rule(event, []) == []


def test_second_price_for_a_room_type_breaks_br_006():
    other = {"category": "room_price", "roomType": " single ", "basePricePerNightEur": 90}
    assert broken(validate_rule(other, [SINGLE])) == ["BR-006"]


def test_changing_a_price_keeps_its_own_room_type():
    assert validate_rule({**SINGLE, "basePricePerNightEur": 85}, [SINGLE], current=SINGLE) == []


def test_changing_the_category_breaks_br_015():
    service = {"category": "service", "name": "Single", "available": True}
    assert broken(validate_rule(service, [SINGLE], current=SINGLE)) == ["BR-015"]


def test_repeated_weekday_is_rejected():
    hours = {"category": "opening_hours", "appliesTo": "bar", "days": ["mon", "mon"], "fromTime": "18:00",
             "toTime": "23:00"}
    assert [error.field for error in validate_rule(hours, [])] == ["days"]


def test_schema_errors_are_mapped_to_business_rules():
    assert from_schema_error("basePricePerNightEur", "greater_than", "").business_rule == "BR-002"
    assert from_schema_error("maximumEventPriceIncreasePercent", "less_than_equal", "").business_rule == "BR-003"
    assert from_schema_error("available", "bool_parsing", "").business_rule == "BR-005"
    assert from_schema_error("eventPricingWindowDays", "int_from_float", "").business_rule == "BR-013"
    assert from_schema_error("title", "missing", "").business_rule == "BR-001"
    assert from_schema_error("startDate", "date_from_datetime_parsing", "bad date").business_rule is None
