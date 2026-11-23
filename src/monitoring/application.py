"""Inquiry Service Monitoring Application (AC-InquiryServiceMonitoringApplication).

BP-MonitorEmailServiceAvaibilityAndResponseCapability: status checks (BR-028, BR-029) and monitoring test emails
(BR-030, BR-031, BR-032) on schedule; one failure alert when a failure starts and one message when it ends (BR-033,
BR-034); an alert that cannot be sent is logged (BR-035). The state is kept in memory (DO-MonitoringState).
"""

import json
import logging
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from monitoring.contract import Contract
from monitoring.mailbox import MonitoringMailboxUnavailable, new_message_id
from monitoring.network_client import NoAnswer

TEST_SUBJECT = "Email Assistant Monitoring Test Email"  # BR-025
REPLY_POLL_SECONDS = 5  # how often the monitoring mailbox is searched while a test is open

log = logging.getLogger("monitoring")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse(moment: str | None) -> datetime | None:
    return datetime.strptime(moment, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if moment else None


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class Failure:
    """One failure kind (availability or response) of DO-MonitoringState."""

    def __init__(self):
        self.since: datetime | None = None
        self.last_error: str | None = None

    @property
    def active(self) -> bool:
        return self.since is not None


class Monitoring:
    def __init__(self, config: dict, network_client, mailbox, contract: Contract, rules_file: Path,
                 monitoring_sender: str, assistant_address: str, alert_recipient: str,
                 timezone_name: str = "Europe/Bratislava", clock: Callable[[], datetime] = now_utc):
        contract.check("MonitoringConfiguration", config)
        self.config, self.parameters = config, config["parameters"]
        self.network_client, self.mailbox, self.contract = network_client, mailbox, contract
        self.rules_file = rules_file
        self.monitoring_sender, self.assistant_address, self.alert_recipient = (
            monitoring_sender, assistant_address, alert_recipient)
        self.zone, self.clock = ZoneInfo(timezone_name), clock
        self.availability, self.response = Failure(), Failure()
        self.failed_checks = 0
        self.first_failed_check_at: datetime | None = None
        self.open_test: dict | None = None
        self.last_test_result: dict | None = None
        start = clock()
        self.next_status_at = self.next_test_at = start  # first checks right away
        self.next_reply_poll_at = start

    # --- schedule ---

    def tick(self) -> None:
        now = self.clock()
        if now >= self.next_status_at:
            self.next_status_at = now + timedelta(seconds=self.parameters["statusCheckIntervalSeconds"])
            self.status_check(now)
        if self.open_test is not None and now >= self.next_reply_poll_at:
            self.next_reply_poll_at = now + timedelta(seconds=REPLY_POLL_SECONDS)
            self.evaluate_test(now)
        if self.open_test is None and now >= self.next_test_at:
            self.next_test_at = now + timedelta(seconds=self.parameters["testIntervalSeconds"])
            self.send_test(now)

    # --- status check (BR-028, BR-029) ---

    def status_check(self, now: datetime) -> None:
        try:
            status = self.network_client.status(self.parameters["statusTimeoutSeconds"])
        except NoAnswer as error:
            self._failed_status_check(now, f"e-mailový asistent neodpovedá na kontrolu stavu ({error})")
            return
        reference = _parse(status["lastSuccessfulCheckAt"]) or _parse(status["startedAt"])  # D-2
        if now - reference > timedelta(seconds=self.parameters["staleAfterSeconds"]):
            self._failed_status_check(now, f"e-mailový asistent od {self._local(reference)} úspešne neskontroloval "
                                           f"schránku ({status['lastError'] or 'bez chyby'})")
            return
        self.failed_checks, self.first_failed_check_at = 0, None
        if self.availability.active:
            self._end_failure(self.availability, "availabilityRecovered", now)

    def _failed_status_check(self, now: datetime, message: str) -> None:
        self.failed_checks += 1
        self.first_failed_check_at = self.first_failed_check_at or now
        log.warning("Status check failed (%d in a row): %s", self.failed_checks, message)
        if not self.availability.active and self.failed_checks >= self.parameters["failedChecksBeforeFailure"]:
            self._start_failure(self.availability, "availabilityFailure", self.first_failed_check_at, message)
        else:
            self.availability.last_error = message

    # --- monitoring test email (BR-030, BR-031, BR-032) ---

    def send_test(self, now: datetime) -> None:
        test = {"from": self.monitoring_sender, "to": self.assistant_address, "subject": TEST_SUBJECT,
                "messageId": new_message_id(self.monitoring_sender), "body": self.config["testEmail"]["body"],
                "sentAt": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
        self.contract.check("TestEmail", test)
        try:
            self.mailbox.send(test)
        except MonitoringMailboxUnavailable as error:
            # no test email, so no reply can come: the test counts as failed
            log.error("Test email could not be sent: %s", error)
            self._test_result(now, test["messageId"], "noReply", None, f"testovací e-mail sa nepodarilo odoslať ({error})")
            return
        self.open_test = {"messageId": test["messageId"], "sentAt": now}
        self.next_reply_poll_at = now
        log.info("Test email %s sent.", test["messageId"])

    def evaluate_test(self, now: datetime) -> None:
        test, limit = self.open_test, timedelta(seconds=self.parameters["replyTimeLimitSeconds"])
        try:
            reply = self.mailbox.find_reply(test["messageId"], since=test["sentAt"])
        except MonitoringMailboxUnavailable as error:
            log.warning("Monitoring mailbox unavailable while waiting for the test reply: %s", error)
            reply = None
        if reply is not None:
            after = (reply.received_at - test["sentAt"]).total_seconds()
            if after > limit.total_seconds():
                self._test_result(now, test["messageId"], "noReply", after,
                                  f"odpoveď na testovací e-mail prišla až po {int(after)} sekundách")
            elif _collapse(self._expected_reply()) in _collapse(reply.body):
                self._test_result(now, test["messageId"], "passed", after, None)
            else:
                self._test_result(now, test["messageId"], "wrongText", after,
                                  "odpoveď na testovací e-mail nemá očakávaný text")
        elif now - test["sentAt"] > limit:
            self._test_result(now, test["messageId"], "noReply", None,
                              f"na testovací e-mail neprišla odpoveď do {int(limit.total_seconds())} sekúnd")

    def _test_result(self, now: datetime, message_id: str, result: str, after: float | None, error: str | None) -> None:
        self.open_test = None
        self.last_test_result = {"messageId": message_id, "result": result, "repliedAfterSeconds": after}
        self.contract.check("TestReplyCheck", self.last_test_result)
        if result == "passed":
            log.info("Test passed after %.0f s.", after)
            if self.response.active:
                self._end_failure(self.response, "responseRecovered", now)
            return
        log.warning("Test failed (%s): %s", result, error)
        if not self.response.active:
            self._start_failure(self.response, "responseFailure", now, error)  # one failed test is enough (BR-032)
        else:
            self.response.last_error = error

    def _expected_reply(self) -> str:
        return json.loads(self.rules_file.read_text(encoding="utf-8"))["system"]["monitoringTestReply"]  # ADR-003

    # --- alerts (BR-033, BR-034, BR-035) ---

    def _start_failure(self, failure: Failure, kind: str, since: datetime, error: str) -> None:
        failure.since, failure.last_error = since, error
        self._alert(kind, since=since, until=None, last_error=error)

    def _end_failure(self, failure: Failure, kind: str, now: datetime) -> None:
        since, error = failure.since, failure.last_error
        failure.since = failure.last_error = None
        self._alert(kind, since=since, until=now, last_error=error)

    def _alert(self, kind: str, since: datetime, until: datetime | None, last_error: str | None) -> None:
        text = self.config["alerts"][kind]
        values = defaultdict(str, since=self._local(since), until=self._local(until) if until else "",
                             lastError=last_error or "")
        alert = {"kind": kind, "from": self.monitoring_sender, "to": self.alert_recipient,
                 "subject": text["subject"].format_map(values), "body": text["body"].format_map(values)}
        self.contract.check("AlertEmail", alert)
        try:
            self.mailbox.send(alert)
            log.info("Alert sent: %s", kind)
        except MonitoringMailboxUnavailable as error:
            log.error("ALERT NOT SENT (%s, since %s): %s – %s", kind, self._local(since), last_error, error)

    def _local(self, moment: datetime) -> str:
        return moment.astimezone(self.zone).strftime("%d.%m.%Y %H:%M:%S")
