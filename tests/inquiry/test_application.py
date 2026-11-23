"""Unit and contract tests of the Inquiry Processing Application beyond the scenarios."""

import json
from datetime import datetime, timezone
from pathlib import Path

from inquiry_processing.application import InquiryProcessing
from inquiry_processing.contract import Contract
from inquiry_processing.mailbox import InboundEmail, MailboxUnavailable
from inquiry_processing.records import Records

REPO = Path(__file__).resolve().parents[2]
CONTRACT = Contract(REPO / "spec/contracts/approved")
ANSWER = {"decision": "answer", "language": "en", "replyBody": "Check-in is from 14:00.",
          "automaticReplyNotice": "This reply was generated automatically.", "usedRuleIds": None, "quotedPrices": []}


class Mailbox:
    def __init__(self, emails, failing_sends=0):
        self.emails, self.failing_sends, self.sent, self.seen, self.labelled = emails, failing_sends, [], set(), set()

    def unread(self):
        return [email for email in self.emails if email.uid not in self.seen]

    def send(self, reply):
        if self.failing_sends:
            self.failing_sends -= 1
            raise MailboxUnavailable("SMTP down")
        self.sent.append(reply)

    def mark_read(self, uid):
        self.seen.add(uid)

    def label_needs_review(self, uid):
        self.labelled.add(uid)


class Model:
    def __init__(self, rule_id):
        self.requests, self.rule_id = [], rule_id

    def prepare_reply(self, request):
        self.requests.append(request)
        return {**ANSWER, "usedRuleIds": [self.rule_id]}


def email(subject="Question", sender="guest@example.com", uid="1"):
    return InboundEmail(uid, f"<{uid}@x>", sender, subject, "When can I check in?",
                        datetime(2027, 4, 20, 22, 30, tzinfo=timezone.utc))


def setup(tmp_path, emails, failing_sends=0, clock=datetime(2027, 4, 20, 22, 30, tzinfo=timezone.utc)):
    shipped = REPO / "config" / "rules.initial.json"
    initial = json.loads(shipped.read_text(encoding="utf-8"))
    rule_set = {"rules": initial["rules"], "system": initial["system"],
                "pricingSettings": {"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 20,
                                    "version": 2, "lastModifiedBy": "manager", "lastModifiedAt": "2027-01-01T00:00:00Z"}}
    (tmp_path / "rules.json").write_text(json.dumps(rule_set, ensure_ascii=False), encoding="utf-8")
    check_in = next(rule["id"] for rule in initial["rules"] if rule.get("title") == "Check-in and check-out")
    mailbox, model, records = Mailbox(emails, failing_sends), Model(check_in), Records(tmp_path / "r.sqlite")
    processing = InquiryProcessing(mailbox, model, records, CONTRACT, tmp_path / "rules.json",
                                   "guest@example.com", "monitoring@example.com", clock=lambda: clock)
    return processing, mailbox, model, records


def test_request_uses_the_real_rules_without_metadata_or_system_section(tmp_path):  # D-4, contract
    processing, _, model, _ = setup(tmp_path, [email()])
    processing.check_mailbox()
    [request] = model.requests
    assert CONTRACT.errors("LanguageModelRequest", request) == []
    assert "system" not in request and all("version" not in rule for rule in request["rules"])
    assert "guest@example.com" not in json.dumps(request)  # the sender address is not passed (D-4)


def test_today_is_the_hotel_date_not_utc(tmp_path):  # settings: Europe/Bratislava
    processing, _, model, _ = setup(tmp_path, [email()])  # 22:30 UTC = 00:30 next day in Bratislava (summer time)
    processing.check_mailbox()
    assert model.requests[0]["answeredOn"] == "2027-04-21"


def test_failed_send_is_retried_and_counted(tmp_path):  # BR-026
    processing, mailbox, _, records = setup(tmp_path, [email()], failing_sends=1)
    processing.check_mailbox()
    assert (records.get("<1@x>")["status"], records.get("<1@x>")["attempts"]) == ("pending", 1)
    processing.check_mailbox()
    assert records.get("<1@x>")["status"] == "answered" and len(mailbox.sent) == 1


def test_test_subject_from_the_configured_sender_is_an_ordinary_inquiry(tmp_path):  # BR-016, BR-025
    processing, mailbox, model, records = setup(tmp_path, [email(subject="Email Assistant Monitoring Test Email")])
    processing.check_mailbox()
    assert len(model.requests) == 1 and records.get("<1@x>")["status"] == "answered"


def test_records_and_replies_match_the_contract(tmp_path):  # contract
    processing, mailbox, _, records = setup(tmp_path, [
        email(uid="1"), email(subject="Email Assistant Monitoring Test Email", sender="monitoring@example.com", uid="2")])
    processing.check_mailbox()
    assert all(CONTRACT.errors("ReplyEmail", reply) == [] for reply in mailbox.sent) and len(mailbox.sent) == 2
    assert all(CONTRACT.errors("EmailProcessingRecord", record) == [] for record in records.all())
    assert {record["status"] for record in records.all()} == {"answered", "testAnswered"}


def test_reply_subject_is_not_prefixed_twice(tmp_path):
    processing, mailbox, _, _ = setup(tmp_path, [email(subject="RE: Question")])
    processing.check_mailbox()
    assert mailbox.sent[0]["subject"] == "RE: Question"


def test_shipped_rule_file_matches_the_contract():  # INT-004, RuleSetFile
    import tempfile
    from rule_config.store import RuleStore  # only the test uses slice 1, to produce a real file
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        RuleStore(folder / "rules.json", folder / "h.jsonl", REPO / "config" / "rules.initial.json").list_rules()
        assert CONTRACT.errors("RuleSetFile", json.loads((folder / "rules.json").read_text(encoding="utf-8"))) == []
