"""Acceptance tests: the approved scenarios of spec/stories/features/US-012..US-014.feature.

The monitoring runs for real against a simulated clock, a scripted status interface and an in-memory mailbox, so
"45 seconds later" takes no time.
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from monitoring.application import Monitoring
from monitoring.contract import Contract
from monitoring.mailbox import MonitoringMailboxUnavailable, Reply
from monitoring.network_client import NoAnswer

scenarios("US-012.feature", "US-013.feature", "US-014.feature")

REPO = Path(__file__).resolve().parents[2]
EXPECTED = "Email Assistant Monitoring Test Email – OK"
SENDER, ASSISTANT, RECIPIENT = "monitoring@example.com", "assistant@example.com", "staff@example.com"
START = datetime(2027, 4, 20, 8, 0, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now


class Status:
    """Scripted status interface: a queue of answers, then the default."""

    def __init__(self, clock):
        self.clock, self.queue, self.default, self.calls = clock, [], "healthy", 0

    def status(self, timeout_seconds):
        self.calls += 1
        behaviour = self.queue.pop(0) if self.queue else self.default
        if behaviour == "down":
            raise NoAnswer("timed out")
        last_ok = self.clock() - timedelta(seconds=120 if behaviour == "stale" else 10)
        moment = lambda m: m.strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"startedAt": moment(START - timedelta(hours=1)), "lastCheckAt": moment(self.clock()),
                "lastCheckOk": behaviour != "stale", "lastSuccessfulCheckAt": moment(last_ok),
                "lastError": "IMAP: timed out" if behaviour == "stale" else None}


class Mailbox:
    """In-memory monitoring mailbox; by default the email assistant answers every test after 5 s."""

    def __init__(self, clock):
        self.clock, self.sent, self.replies = clock, [], {}
        self.reply_after, self.reply_text, self.send_fails = 5, EXPECTED, False

    def send(self, email):
        if self.send_fails:
            raise MonitoringMailboxUnavailable("SMTP: connection refused")
        self.sent.append(email)
        if email["subject"] == "Email Assistant Monitoring Test Email" and self.reply_after is not None:
            self.replies[email["messageId"]] = Reply(self.reply_text, self.clock() + timedelta(seconds=self.reply_after))

    def find_reply(self, message_id, since):
        reply = self.replies.get(message_id)
        return reply if reply and reply.received_at <= self.clock() else None

    def alerts(self, kind=None):
        return [e for e in self.sent if "kind" in e and (kind is None or e["kind"] == kind)]


class World:
    def __init__(self, tmp_path):
        self.clock = Clock()
        self.status, self.mailbox = Status(self.clock), Mailbox(self.clock)
        rules = tmp_path / "rules.json"
        rules.write_text(json.dumps({"rules": [], "pricingSettings": {}, "system": {"monitoringTestReply": EXPECTED}}),
                         encoding="utf-8")
        config = json.loads((REPO / "config/monitoring.json").read_text(encoding="utf-8"))
        self.monitoring = Monitoring(config, self.status, self.mailbox, Contract(REPO / "spec/contracts/approved"),
                                     rules, SENDER, ASSISTANT, RECIPIENT, clock=self.clock)
        self.alerts_before = 0

    def run(self, seconds):
        for _ in range(seconds + 1):
            self.monitoring.tick()
            self.clock.now += timedelta(seconds=1)
        self.clock.now -= timedelta(seconds=1)

    def new_alerts(self, kind=None):
        return self.mailbox.alerts(kind)[self.alerts_before:] if kind is None else [
            a for a in self.mailbox.alerts()[self.alerts_before:] if a["kind"] == kind]


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# --- Given ---

@given("the email assistant answers status checks")
def answers(world):
    world.status.default = "healthy"


@given("its last successful mailbox check was 10 seconds ago")
def recent(world):
    world.status.default = "healthy"


@given("its last successful mailbox check was 2 minutes ago")
def stale(world):
    world.status.default = "stale"


@given("the email assistant does not answer status checks")
def down(world):
    world.status.default = "down"


@given("the email assistant does not answer the next status check")
def down_once(world):
    world.status.queue.append("down")


@given("it answers again afterwards with a recent mailbox check")
def healthy_afterwards(world):
    world.status.default = "healthy"


@given("the system section contains the reply to the monitoring test email")
def system_reply(world):
    assert world.monitoring._expected_reply() == EXPECTED


@given("an availability failure has been reported to the alert recipient")
def failure_reported(world):
    world.status.default = "down"
    world.run(31)
    assert len(world.mailbox.alerts("availabilityFailure")) == 1
    world.alerts_before = len(world.mailbox.alerts())


@given("the monitoring sender's mailbox cannot send emails")
def cannot_send(world):
    world.mailbox.send_fails = True


# --- When ---

@when("the monitoring makes two status checks")
def two_checks(world):
    world.alerts_before = len(world.mailbox.alerts())
    world.calls_before = world.status.calls
    world.run(31)
    assert world.status.calls - world.calls_before == 2


@when("the monitoring sends a monitoring test email")
def sends_test(world):
    world.mailbox.reply_after = None  # the next step decides about the reply
    world.alerts_before = len(world.mailbox.alerts())
    world.monitoring.tick()
    world.test_id = world.monitoring.open_test["messageId"]


@when("the test reply with the expected text arrives after 20 seconds")
def reply_in_time(world):
    world.mailbox.replies[world.test_id] = Reply(EXPECTED, world.clock() + timedelta(seconds=20))
    world.run(46)


@when("no test reply arrives within 45 seconds")
def no_reply(world):
    world.run(50)


@when("a test reply with a different text arrives after 20 seconds")
def wrong_reply(world):
    world.mailbox.replies[world.test_id] = Reply("Dobrý deň, ďakujeme za otázku.", world.clock() + timedelta(seconds=20))
    world.run(46)


@when(parsers.parse("the email assistant still does not answer at the next {count:d} status checks"))
def still_down(world, count):
    world.run(30 * count)


@when("the email assistant answers the next status check with a recent mailbox check")
def back_up(world):
    world.status.default = "healthy"
    world.run(30)


# --- Then ---

@then("no failure alert is sent")
def no_alert(world):
    assert [a for a in world.new_alerts() if a["kind"].endswith("Failure")] == []


@then("exactly one failure alert is sent to the alert recipient")
def one_alert(world):
    [alert] = world.new_alerts("availabilityFailure")
    assert alert["to"] == RECIPIENT and alert["from"] == SENDER


@then("the alert says that the email assistant is not available and since when")
def alert_unavailable(world):
    [alert] = world.new_alerts("availabilityFailure")
    assert "nie je dostupný od 20.04.2027 10:00:00" in alert["body"]  # first failed check, hotel time
    assert "neodpovedá na kontrolu stavu" in alert["body"]


@then("the alert says that the email assistant does not check the mailbox")
def alert_stale(world):
    [alert] = world.new_alerts("availabilityFailure")
    assert "neskontroloval schránku" in alert["body"]


@then("the test has passed")
def passed(world):
    assert world.monitoring.last_test_result["result"] == "passed"
    assert world.monitoring.last_test_result["repliedAfterSeconds"] == 20


@then("the test has failed")
def failed(world):
    assert world.monitoring.last_test_result["result"] in ("noReply", "wrongText")
    assert world.monitoring.last_test_result["messageId"] == world.test_id


@then("a failure alert says that test emails are not answered")
def alert_no_reply(world):
    [alert] = world.new_alerts("responseFailure")
    assert "neodpovedá správne na testovacie e-maily" in alert["body"] and "neprišla odpoveď" in alert["body"]


@then("no further failure alert is sent")
def no_further(world):
    assert world.new_alerts() == []


@then("the alert recipient receives a message that the email assistant is available again")
def recovered(world):
    [message] = world.new_alerts("availabilityRecovered")
    assert message["to"] == RECIPIENT and "opäť dostupný" in message["body"]


@then("the failure is written to the monitoring log")
def logged(world, caplog):
    not_sent = [r for r in caplog.records if r.name == "monitoring" and "ALERT NOT SENT" in r.getMessage()]
    assert any("availabilityFailure" in r.getMessage() for r in not_sent)
    assert world.mailbox.sent == [] and world.monitoring.availability.active


@then("the monitoring keeps checking")
def keeps_checking(world):
    calls = world.status.calls
    world.run(60)
    assert world.status.calls == calls + 2
