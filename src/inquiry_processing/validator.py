"""Validator for Generated reply (AC-ValidatorForGeneratedReply) – checks a prepared reply without AI (ValidationResult)."""

import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
# "106.80 EUR", "106,80 €", "€89", "EUR 89" – the amount next to a euro sign or "EUR"
AMOUNT = re.compile(r"(?:(?:€|\bEUR\b)\s*(\d+(?:[.,]\d{1,2})?)|(\d+(?:[.,]\d{1,2})?)\s*(?:€|EUR\b))", re.IGNORECASE)


def _key(text: str) -> str:
    return text.strip().casefold()


def _money(value) -> Decimal:
    return Decimal(str(value).replace(",", ".")).quantize(CENT, rounding=ROUND_HALF_UP)


def price_for_night(base_price, night: date | None, answered_on: date, events: list[dict], pricing: dict) -> Decimal:
    """BR-020: the full event increase applies when the night lies within an event's dates and the email is
    answered no earlier than the event's start date minus the event pricing window; rounded to whole cents."""
    base = _money(base_price)
    if night is None:
        return base
    window = timedelta(days=pricing["eventPricingWindowDays"])
    for event in events:
        start, end = date.fromisoformat(event["startDate"]), date.fromisoformat(event["endDate"])
        if start <= night <= end and answered_on >= start - window:
            factor = 1 + Decimal(str(pricing["maximumEventPriceIncreasePercent"])) / 100
            return (base * factor).quantize(CENT, rounding=ROUND_HALF_UP)
    return base


def _nights(quoted: dict) -> list[date | None]:
    first = quoted["firstNight"] or quoted["lastNight"]
    last = quoted["lastNight"] or quoted["firstNight"]
    if first is None:
        return [None]
    first, last = date.fromisoformat(first), date.fromisoformat(last)
    return [first + timedelta(days=offset) for offset in range((last - first).days + 1)]


def _amounts_in_rules(rules: list[dict], cited_ids: list[str]) -> set[Decimal]:
    """EUR amounts written in the text fields of the cited rules."""
    amounts = set()
    for rule in rules:
        if rule["id"] in cited_ids:
            for value in rule.values():
                if isinstance(value, str):
                    amounts |= {_money(m.group(1) or m.group(2)) for m in AMOUNT.finditer(value)}
    return amounts


def validate(request: dict) -> dict:
    """ValidationRequest -> ValidationResult."""
    result, rules = request["result"], request["ruleSet"]["rules"]
    pricing, answered_on = request["ruleSet"]["pricingSettings"], date.fromisoformat(request["answeredOn"])
    base_prices = {_key(rule["roomType"]): rule["basePricePerNightEur"] for rule in rules if rule["category"] == "room_price"}
    events = [rule for rule in rules if rule["category"] == "event"]
    violations = []

    def violation(check, message, business_rule):
        violations.append({"check": check, "message": message, "businessRule": business_rule})

    for quoted in result["quotedPrices"]:
        room_type = _key(quoted["roomType"])
        if room_type not in base_prices:
            violation("roomTypeExists", f"Room type {quoted['roomType']!r} is not in the rule set.", "BR-021")
            continue
        for night in _nights(quoted):
            expected = price_for_night(base_prices[room_type], night, answered_on, events, pricing)
            if _money(quoted["pricePerNightEur"]) != expected:
                violation("priceMatches", f"{quoted['roomType']} on {night or 'any night'}: quoted "
                          f"{_money(quoted['pricePerNightEur'])} EUR, expected {expected} EUR.", "BR-020")

    allowed_amounts = {_money(quoted["pricePerNightEur"]) for quoted in result["quotedPrices"]}
    allowed_amounts |= _amounts_in_rules(rules, result["usedRuleIds"])  # e.g. "12 EUR per person" (contract 0.1.1)
    for match in AMOUNT.finditer(result["replyBody"]):
        amount = _money(match.group(1) or match.group(2))
        if amount not in allowed_amounts:
            violation("amountsQuoted", f"The reply states {amount} EUR, which is neither a quoted price nor an "
                                       f"amount from a cited rule.", "BR-021")

    rule_ids = {rule["id"] for rule in rules}
    for rule_id in result["usedRuleIds"]:
        if rule_id not in rule_ids:
            violation("rulesCited", f"The reply cites rule {rule_id!r}, which is not in the rule set.", "BR-018")

    if not result["automaticReplyNotice"].strip():
        violation("noticePresent", "The automatic-reply notice is blank.", "BR-027")
    return {"valid": not violations, "violations": violations}
