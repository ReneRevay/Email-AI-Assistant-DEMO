"""Acceptance tests: the approved scenarios of spec/stories/features/US-007..US-011.feature.

The email assistant runs for real; the mailbox is in memory and the language model is scripted, so the tests check
the system's behaviour (checks, escalation, records, replies), not the wording of the AI.
"""

import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from inquiry_processing.application import InquiryProcessing
from inquiry_processing.contract import Contract
from inquiry_processing.language_model import LanguageModelUnavailable
from inquiry_processing.mailbox import InboundEmail
from inquiry_processing.records import Records

scenarios("US-007.feature", "US-008.feature", "US-009.feature", "US-010.feature", "US-011.feature")

REPO = Path(__file__).resolve().parents[2]
CONFIGURED = "guest@example.com"
MONITORING = "monitoring@example.com"
TEST_REPLY = "Email Assistant Monitoring Test Email – OK"
NOTICE = {"en": "This reply was generated automatically.", "sk": "Táto odpoveď bola vytvorená automaticky."}
MONTHS = {name: number for number, name in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], start=1)}
# Expected prices from the approved scenarios SC-008-01/02/04/05 (an oracle independent of the code under test)
EXPECTED_PRICE = {("2 March", "10 March"): "89.00", ("20 April", "5 May"): "106.80",
                  ("2 March", "5 May"): "89.00", ("20 April", "10 May"): "89.00"}


def day(text: str) -> date:
    number, month = text.split()
    return date(2027, MONTHS[month], int(number))


class FakeMailbox:
    def __init__(self):
        self.emails, self.seen, self.labels, self.sent = {}, set(), {}, []

    def add(self, sender, subject, body):
        uid = str(len(self.emails) + 1)
        self.emails[uid] = InboundEmail(uid, f"<{uid}@example.com>", sender, subject, body,
                                        datetime(2027, 3, 1, 9, 0, tzinfo=timezone.utc))
        return uid

    def unread(self):  # the real mailbox fetches only the two senders; the application must filter anyway
        return [email for uid, email in self.emails.items() if uid not in self.seen]

    def send(self, reply):
        self.sent.append(reply)

    def mark_read(self, uid):
        self.seen.add(uid)

    def label_needs_review(self, uid):
        self.labels.setdefault(uid, set()).add("Needs review")


class ScriptedLanguageModel:
    def __init__(self):
        self.results, self.calls, self.unavailable = {}, 0, False

    def prepare_reply(self, request):
        self.calls += 1
        if self.unavailable:
            raise LanguageModelUnavailable("AI service unavailable (scripted)")
        return self.results[request["email"]["body"]]


class World:
    def __init__(self, tmp_path):
        self.rules, self.pricing = [], {"eventPricingWindowDays": 0, "maximumEventPriceIncreasePercent": 0}
        self.rules_file = tmp_path / "rules.json"
        self.mailbox, self.model = FakeMailbox(), ScriptedLanguageModel()
        self.records = Records(tmp_path / "records.sqlite")
        self.today = day("2 March")
        self.uid = None
        self.sent_before = 0
        self.contract = Contract(REPO / "spec/contracts/approved")
        self.processing = InquiryProcessing(
            self.mailbox, self.model, self.records, self.contract, self.rules_file, CONFIGURED, MONITORING,
            clock=lambda: datetime(self.today.year, self.today.month, self.today.day, 9, 0, tzinfo=timezone.utc))

    def add_rule(self, rule_id, **content):
        if all(rule["id"] != rule_id for rule in self.rules):
            self.rules.append({"id": rule_id, **content, "version": 1, "lastModifiedBy": "setup",
                               "lastModifiedAt": "2027-01-01T00:00:00Z"})

    def write_rules(self):
        rule_set = {"rules": self.rules,
                    "pricingSettings": {**self.pricing, "version": 1, "lastModifiedBy": None, "lastModifiedAt": None},
                    "system": {"monitoringTestReply": TEST_REPLY}}
        self.contract.check("RuleSetFile", rule_set)
        self.rules_file.write_text(json.dumps(rule_set), encoding="utf-8")

    def check(self):
        self.write_rules()
        self.processing.check_mailbox()

    def inquiry(self, body, result, sender=CONFIGURED):
        self.uid = self.mailbox.add(sender, "Question", body)
        self.model.results[body] = result

    def new_replies(self, to=None):
        return [r for r in self.mailbox.sent[self.sent_before:] if to is None or r["to"] == to]

    def record(self):
        return self.records.get(self.mailbox.emails[self.uid].message_id)


def answer(language, body, rule_ids, prices=()):
    return {"decision": "answer", "language": language, "replyBody": body, "automaticReplyNotice": NOTICE[language],
            "usedRuleIds": list(rule_ids), "quotedPrices": list(prices)}


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# --- Given: rule set and date ---

@given("the rule set says that check-in is from 14:00")
@given("the rule set says nothing about airport transfers")
def check_in_rule(world):
    world.add_rule("rule-check-in", category="hotel_information", title="Check-in", text="Check-in is from 14:00.")


@given("the system section contains the reply to the monitoring test email")
def system_section(world):
    world.write_rules()
    assert json.loads(world.rules_file.read_text(encoding="utf-8"))["system"]["monitoringTestReply"] == TEST_REPLY


@given("the base price of a one-bedroom room is 89 EUR per night")
def one_bedroom_price(world):
    world.add_rule("rule-one-bedroom", category="room_price", roomType="One-bedroom room", basePricePerNightEur=89.0)


@given(parsers.parse('the event "{name}" lasts from {start} to {end}'))
def event(world, name, start, end):
    world.add_rule("rule-festival", category="event", name=name, startDate=day(start).isoformat(),
                   endDate=day(end).isoformat())


@given(parsers.parse("the event pricing window is {days:d} days and the maximum event price increase is {percent:d} percent"))
def pricing(world, days, percent):
    world.pricing = {"eventPricingWindowDays": days, "maximumEventPriceIncreasePercent": percent}


@given(parsers.parse("today is {text}"))
def today(world, text):
    world.today = day(text)
    world.today_text = text


# --- Given: emails ---

@given(parsers.parse('an unread inquiry email from the configured sender asks "{question}"'))
def inquiry(world, question):
    scripts = {
        "When can I check in?": answer("en", "Check-in is from 14:00.", ["rule-check-in"]),
        "Do you offer an airport transfer?": {"decision": "escalate", "reason": "notCoveredByRules",
                                              "explanation": "No rule about airport transfers."},
        "Do you have a free double room on 5 May?": {"decision": "escalate", "reason": "availabilityOrBooking",
                                                     "explanation": "The guest asks about a free room."},
    }
    world.inquiry(question, scripts[question])


@given(parsers.parse('an unread inquiry email from the configured sender asks in Slovak "{question}"'))
def inquiry_in_slovak(world, question):
    world.inquiry(question, answer("sk", "Check-in je možný od 14:00.", ["rule-check-in"]))


@given(parsers.parse("an unread inquiry email from the configured sender asks for the price of a one-bedroom room "
                     "for the night of {night}"))
def price_inquiry(world, night):
    price = EXPECTED_PRICE[(world.today_text, night)]
    world.night = day(night).isoformat()
    world.inquiry(f"How much is a one-bedroom room for the night of {night}?", answer(
        "en", f"A one-bedroom room costs {price} EUR per night.", ["rule-one-bedroom", "rule-festival"],
        [{"roomType": "One-bedroom room", "firstNight": world.night, "lastNight": world.night,
          "pricePerNightEur": float(price)}]))


@given("the prepared reply quotes 120 EUR per night")
def wrong_price(world):
    body = world.mailbox.emails[world.uid].body
    world.model.results[body] = answer(
        "en", "A one-bedroom room costs 120.00 EUR per night.", ["rule-one-bedroom"],
        [{"roomType": "One-bedroom room", "firstNight": world.night, "lastNight": world.night,
          "pricePerNightEur": 120.0}])


@given(parsers.parse('an unread email from another sender asks "{question}"'))
def other_sender(world, question):
    check_in_rule(world)
    world.inquiry(question, answer("en", "Check-in is from 14:00.", ["rule-check-in"]), sender="someone@example.org")


@given(parsers.parse('an unread email from the monitoring sender with the subject "{subject}" is in the inbox'))
def monitoring_email(world, subject):
    world.uid = world.mailbox.add(MONITORING, subject, "Monitoring test")


@given(parsers.parse('an unread email from an unknown sender with the subject "{subject}" is in the inbox'))
def unknown_test_email(world, subject):
    world.uid = world.mailbox.add("stranger@example.org", subject, "Monitoring test")


@given("an inquiry email from the configured sender was already answered automatically")
def already_answered(world):
    check_in_rule(world)
    inquiry(world, "When can I check in?")
    world.check()
    assert world.record()["status"] == "answered"


@given("the email has been marked as unread again")
def marked_unread(world):
    world.mailbox.seen.discard(world.uid)


@given("the AI service is unavailable")
def ai_unavailable(world):
    world.model.unavailable = True


@given("the AI service was unavailable at the last 2 mailbox checks")
def ai_was_unavailable(world):
    check_in_rule(world)
    world.model.unavailable = True
    world.check()
    world.check()
    assert (world.record()["status"], world.record()["attempts"]) == ("pending", 2)


# --- When ---

@when("the email assistant checks the mailbox")
def check_mailbox(world):
    world.sent_before = len(world.mailbox.sent)
    world.calls_before = world.model.calls
    world.check()


# --- Then ---

@then("the guest receives a reply that check-in is from 14:00")
def reply_check_in(world):
    [reply] = world.new_replies(CONFIGURED)
    assert "14:00" in reply["body"] and reply["subject"] == "Re: Question"
    assert reply["inReplyTo"] == world.mailbox.emails[world.uid].message_id


@then(parsers.parse('the reply says that it was generated automatically and is signed "{signature}"'))
def notice_and_signature(world, signature):
    [reply] = world.new_replies(CONFIGURED)
    assert reply["body"].endswith(f"\n\n{NOTICE['en']}\n\n{signature}")


@then("the inquiry email is marked as read")
@then("the test email is marked as read")
def marked_read(world):
    assert world.uid in world.mailbox.seen


@then("the handling is recorded as an automatic reply")
def recorded_answer(world):
    record = world.record()
    assert record["status"] == "answered" and record["replySent"] == world.new_replies()[0]["body"]


@then("the guest receives a reply in Slovak")
def reply_in_slovak(world):
    [reply] = world.new_replies(CONFIGURED)
    assert reply["body"].startswith("Check-in je možný od 14:00.") and NOTICE["sk"] in reply["body"]


@then("the guest receives no reply")
@then("the sender receives no reply")
def no_reply(world):
    assert world.new_replies() == []


@then(parsers.parse('the inquiry email stays unread with the label "{label}"'))
def unread_with_label(world, label):
    assert world.uid not in world.mailbox.seen and label in world.mailbox.labels.get(world.uid, set())


@then("the inquiry email stays unread without a label")
@then("the email stays unread without a label")
def unread_without_label(world):
    assert world.uid not in world.mailbox.seen and not world.mailbox.labels.get(world.uid)


@then("the handling is recorded as an escalation with its reason")
def recorded_escalation(world):
    record = world.record()
    assert (record["status"], record["escalationReason"]) == ("escalated", "notCoveredByRules") and record["reason"]


@then(parsers.parse("the guest receives a reply that quotes {price} EUR per night"))
def reply_quotes(world, price):
    [reply] = world.new_replies(CONFIGURED)
    amounts = {Decimal(a.replace(",", ".")) for a in re.findall(r"(\d+(?:[.,]\d+)?) EUR", reply["body"])}
    assert amounts == {Decimal(price)}


@then("the handling is recorded as an escalation because of a wrong price")
def recorded_wrong_price(world):
    assert (world.record()["status"], world.record()["escalationReason"]) == ("escalated", "wrongPrice")


@then("the handling is recorded as an escalation because it asks about availability")
def recorded_availability(world):
    assert (world.record()["status"], world.record()["escalationReason"]) == ("escalated", "availabilityOrBooking")


@then("the guest receives no second reply")
def no_second_reply(world):
    assert world.new_replies() == [] and len(world.mailbox.sent) == 1


@then("the handling is recorded as an escalation because the AI service was unavailable")
def recorded_unavailable(world):
    record = world.record()
    assert (record["status"], record["escalationReason"], record["attempts"]) == ("escalated", "serviceUnavailable", 3)


@then("the monitoring sender receives the reply to the monitoring test email unchanged")
def monitoring_reply(world):
    [reply] = world.new_replies(MONITORING)
    assert reply["body"] == TEST_REPLY and reply["kind"] == "testReply"


@then("the AI service was not used")
def ai_not_used(world):
    assert world.model.calls == world.calls_before
