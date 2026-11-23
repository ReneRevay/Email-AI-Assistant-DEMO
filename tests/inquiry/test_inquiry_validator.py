"""Unit tests of the Validator for Generated reply (inquiry_processing/validator.py)."""

from datetime import date
from decimal import Decimal

from inquiry_processing.validator import price_for_night, validate

FESTIVAL = {"id": "e1", "category": "event", "name": "Music festival", "startDate": "2027-05-04", "endDate": "2027-05-06"}
ROOM = {"id": "r1", "category": "room_price", "roomType": "One-bedroom room", "basePricePerNightEur": 89.0}
PRICING = {"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 20}


def price(night, answered):
    return price_for_night(89, date.fromisoformat(night) if night else None, date.fromisoformat(answered),
                           [FESTIVAL], PRICING)


def test_event_night_answered_within_the_window_gets_the_full_increase():  # BR-020, SC-008-02
    assert price("2027-05-05", "2027-04-20") == Decimal("106.80")


def test_event_night_answered_too_early_gets_the_base_price():  # SC-008-04
    assert price("2027-05-05", "2027-03-02") == Decimal("89.00")


def test_night_outside_the_event_gets_the_base_price_even_in_the_window():  # SC-008-05
    assert price("2027-05-10", "2027-04-20") == Decimal("89.00")


def test_window_starts_exactly_window_days_before_the_event():
    assert price("2027-05-04", "2027-04-13") == Decimal("106.80")
    assert price("2027-05-04", "2027-04-12") == Decimal("89.00")


def test_first_and_last_event_day_are_included():
    assert price("2027-05-04", "2027-05-01") == price("2027-05-06", "2027-05-01") == Decimal("106.80")


def test_no_dates_means_the_base_price():
    assert price(None, "2027-05-05") == Decimal("89.00")


def test_rounding_to_cents_half_up():
    assert price_for_night(10.05, date(2027, 5, 5), date(2027, 5, 1), [FESTIVAL],
                           {"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 10}) == Decimal("11.06")


def request(body, prices, used=("r1",), notice="This reply was generated automatically.", answered="2027-04-20"):
    return {"answeredOn": answered,
            "result": {"decision": "answer", "language": "en", "replyBody": body, "automaticReplyNotice": notice,
                       "usedRuleIds": list(used), "quotedPrices": prices},
            "ruleSet": {"rules": [ROOM, FESTIVAL], "pricingSettings": PRICING}}


def quoted(price_value, first="2027-05-05", last="2027-05-05", room="One-bedroom room"):
    return {"roomType": room, "firstNight": first, "lastNight": last, "pricePerNightEur": price_value}


def checks(result):
    return [violation["check"] for violation in result["violations"]]


def test_correct_reply_is_valid():
    assert validate(request("It costs 106.80 EUR per night.", [quoted(106.8)])) == {"valid": True, "violations": []}


def test_wrong_price_is_found():  # BR-021, SC-008-03
    assert checks(validate(request("It costs 120 EUR.", [quoted(120)]))) == ["priceMatches"]


def test_stay_crossing_the_event_must_be_split():
    assert checks(validate(request("106.80 EUR", [quoted(106.8, "2027-05-05", "2027-05-08")]))) == ["priceMatches", "priceMatches"]
    split = [quoted(106.8, "2027-05-05", "2027-05-06"), quoted(89, "2027-05-07", "2027-05-08")]
    assert validate(request("106.80 EUR and 89.00 EUR", split))["valid"]


def test_room_type_is_matched_like_br_006():
    assert validate(request("106.80 EUR", [quoted(106.8, room="  one-bedroom ROOM ")]))["valid"]
    assert checks(validate(request("106.80 EUR", [quoted(106.8, room="Suite")]))) == ["roomTypeExists"]


def test_amount_in_the_text_that_is_not_quoted_is_found():  # D-3
    for text in ["Only 99 EUR!", "Only €99.", "Only 99,00 €.", "Only EUR 99."]:
        assert checks(validate(request(f"It costs 106.80 EUR. {text}", [quoted(106.8)]))) == ["amountsQuoted"], text


def test_cited_rule_must_exist():  # D-4, BR-018
    assert checks(validate(request("Check-in is from 14:00.", [], used=("r1", "invented")))) == ["rulesCited"]


def test_blank_notice_is_found():  # BR-027
    assert checks(validate(request("Check-in is from 14:00.", [], notice="   "))) == ["noticePresent"]


BREAKFAST = {"id": "s1", "category": "service", "name": "Breakfast", "available": True,
             "description": "Buffet breakfast; 12 EUR per person if not included in the price."}


def breakfast_request(body, used):
    req = request(body, [], used=used)
    req["ruleSet"]["rules"].append(BREAKFAST)
    return req


def test_amount_from_a_cited_rule_is_allowed():  # contract 0.1.1
    assert validate(breakfast_request("Breakfast costs 12 EUR per person.", ["s1"]))["valid"]


def test_amount_from_a_rule_that_is_not_cited_is_not_allowed():
    assert checks(validate(breakfast_request("Breakfast costs 12 EUR per person.", ["r1"]))) == ["amountsQuoted"]


def test_changed_amount_from_a_cited_rule_is_not_allowed():
    assert checks(validate(breakfast_request("Breakfast costs 10 EUR per person.", ["s1"]))) == ["amountsQuoted"]
