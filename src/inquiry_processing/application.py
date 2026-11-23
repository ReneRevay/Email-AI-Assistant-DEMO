"""Inquiry Processing Application (AC-InquiryProcessingApplication) – one mailbox check (BP-ProcessCustomerHotelInquiries).

For each unread email: a monitoring test email gets the fixed reply without AI (BR-025); an inquiry email gets a reply
prepared by the language model and checked by the validator, or is escalated (BR-019); every handled email has one
record (BR-017); failures are retried and escalated after 3 attempts (BR-026).
"""

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from inquiry_processing import validator
from inquiry_processing.contract import Contract
from inquiry_processing.language_model import LanguageModelUnavailable
from inquiry_processing.mailbox import InboundEmail, MailboxUnavailable
from inquiry_processing.records import Records

TEST_SUBJECT = "Email Assistant Monitoring Test Email"
SIGNATURE = "Hotel Tilia"
MAX_ATTEMPTS = 3
RULE_METADATA = {"version", "lastModifiedBy", "lastModifiedAt"}

log = logging.getLogger("inquiry_processing")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class InquiryProcessing:
    def __init__(self, mailbox, language_model, records: Records, contract: Contract, rules_file: Path,
                 configured_sender: str, monitoring_sender: str, timezone_name: str = "Europe/Bratislava",
                 clock: Callable[[], datetime] = now_utc):
        self.mailbox = mailbox
        self.language_model = language_model
        self.records = records
        self.contract = contract
        self.rules_file = rules_file
        self.configured_sender = configured_sender.lower()
        self.monitoring_sender = monitoring_sender.lower()
        self.zone = ZoneInfo(timezone_name)
        self.clock = clock

    def check_mailbox(self) -> None:
        emails = self.mailbox.unread()
        if not emails:
            return
        rule_set = json.loads(self.rules_file.read_text(encoding="utf-8"))
        self.contract.check("RuleSetFile", rule_set)
        for email in emails:
            self.handle(email, rule_set)

    # --- one email ---

    def handle(self, email: InboundEmail, rule_set: dict) -> None:
        record = self.records.get(email.message_id)
        if record is not None and record["status"] != "pending":
            return  # handled before, never again (BR-017)
        if email.sender == self.monitoring_sender and email.subject == TEST_SUBJECT:
            self._answer_test_email(email, rule_set, record)
        elif email.sender == self.configured_sender:
            self._answer_inquiry(email, rule_set, record)
        # any other email is not touched (BR-016)

    def _answer_test_email(self, email: InboundEmail, rule_set: dict, record: dict | None) -> None:
        reply = self._reply(email, "testReply", rule_set["system"]["monitoringTestReply"])  # unchanged, no AI
        try:
            self.mailbox.send(reply)
            self.mailbox.mark_read(email.uid)
        except MailboxUnavailable as error:
            self._failed_attempt(email, record, str(error))
            return
        self._save(email, record, "testAnswered", reply_sent=reply["body"])

    def _answer_inquiry(self, email: InboundEmail, rule_set: dict, record: dict | None) -> None:
        rules = [{key: value for key, value in rule.items() if key not in RULE_METADATA} for rule in rule_set["rules"]]
        pricing = {key: rule_set["pricingSettings"][key]
                   for key in ("eventPricingWindowDays", "maximumEventPriceIncreasePercent")}
        answered_on = self.clock().astimezone(self.zone).date().isoformat()
        request = {"answeredOn": answered_on, "email": {"subject": email.subject, "body": email.body},
                   "rules": rules, "pricingSettings": pricing}
        self.contract.check("LanguageModelRequest", request)
        try:
            result = self.language_model.prepare_reply(request)
        except LanguageModelUnavailable as error:
            self._failed_attempt(email, record, str(error))
            return

        if result["decision"] == "escalate":
            self._escalate(email, record, result["reason"], result["explanation"])
            return
        validation = validator.validate({"answeredOn": answered_on, "result": result,
                                         "ruleSet": {"rules": rules, "pricingSettings": pricing}})
        self.contract.check("ValidationResult", validation)
        if not validation["valid"]:
            price_checks = {"roomTypeExists", "priceMatches", "amountsQuoted"}
            reason = ("wrongPrice" if any(v["check"] in price_checks for v in validation["violations"])
                      else "invalidReply")
            self._escalate(email, record, reason, " ".join(v["message"] for v in validation["violations"]))
            return

        body = f"{result['replyBody'].strip()}\n\n{result['automaticReplyNotice'].strip()}\n\n{SIGNATURE}"
        reply = self._reply(email, "automaticReply", body)
        try:
            self.mailbox.send(reply)
            self.mailbox.mark_read(email.uid)
        except MailboxUnavailable as error:
            self._failed_attempt(email, record, str(error))
            return
        self._save(email, record, "answered", reply_sent=body)

    # --- helpers ---

    def _reply(self, email: InboundEmail, kind: str, body: str) -> dict:
        subject = email.subject if re.match(r"^re:", email.subject, re.IGNORECASE) else f"Re: {email.subject}"
        reply = {"kind": kind, "to": email.sender, "subject": subject, "inReplyTo": email.message_id,
                 "references": email.message_id, "body": body}
        self.contract.check("ReplyEmail", reply)
        return reply

    def _escalate(self, email: InboundEmail, record: dict | None, reason: str, explanation: str) -> None:
        try:
            self.mailbox.label_needs_review(email.uid)  # stays unread (BR-019)
        except MailboxUnavailable as error:
            self._failed_attempt(email, record, str(error))
            return
        self._save(email, record, "escalated", reason=explanation, escalation_reason=reason)
        log.info("Escalated %s (%s): %s", email.message_id, reason, explanation)

    def _failed_attempt(self, email: InboundEmail, record: dict | None, error: str) -> None:
        attempts = (record["attempts"] if record else 0) + 1
        log.warning("Attempt %d for %s failed: %s", attempts, email.message_id, error)
        if attempts >= MAX_ATTEMPTS:
            try:
                self.mailbox.label_needs_review(email.uid)
            except MailboxUnavailable:
                pass  # the record still tells staff; the label follows when Gmail answers again
            self._save(email, record, "escalated", attempts=attempts, reason=error,
                       escalation_reason="serviceUnavailable")
        else:
            self._save(email, record, "pending", attempts=attempts, reason=error)

    def _save(self, email: InboundEmail, record: dict | None, status: str, attempts: int | None = None,
              reason: str | None = None, escalation_reason: str | None = None, reply_sent: str | None = None) -> None:
        new = {"messageId": email.message_id, "sender": email.sender, "subject": email.subject,
               "receivedAt": iso(email.received_at), "status": status,
               "attempts": attempts if attempts is not None else (record["attempts"] if record else 0),
               "reason": reason, "escalationReason": escalation_reason, "replySent": reply_sent,
               "updatedAt": iso(self.clock())}
        self.contract.check("EmailProcessingRecord", new)
        self.records.save(new)
