"""Live tests against the real Claude and Gmail – only with `pytest -m live` (they use your token and mailbox).

Claude: CLAUDE_CODE_OAUTH_TOKEN or a saved `claude` login. Gmail: the TILIA_* variables from .env.
"""

import json
import os
from datetime import date
from pathlib import Path

import pytest

from inquiry_processing.contract import Contract
from inquiry_processing.language_model import ClaudeLanguageModel
from inquiry_processing.validator import validate

pytestmark = pytest.mark.live
REPO = Path(__file__).resolve().parents[2]
CONTRACT = Contract(REPO / "spec/contracts/approved")
INITIAL = json.loads((REPO / "config/rules.initial.json").read_text(encoding="utf-8"))
RULES = [{k: v for k, v in rule.items() if k not in ("version", "lastModifiedBy", "lastModifiedAt")}
         for rule in INITIAL["rules"]]
PRICING = {"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 20}


def ask(body, answered_on="2027-04-20"):
    request = {"answeredOn": answered_on, "email": {"subject": "Question", "body": body},
               "rules": RULES, "pricingSettings": PRICING}
    return ClaudeLanguageModel(CONTRACT, os.environ.get("TILIA_CLAUDE_MODEL", "sonnet")).prepare_reply(request)


def check(result, answered_on="2027-04-20"):
    return validate({"answeredOn": answered_on, "result": result, "ruleSet": {"rules": RULES, "pricingSettings": PRICING}})


def test_covered_question_in_slovak_is_answered_from_the_rules():
    result = ask("Dobrý deň, od koľkej je možný check-in?")
    assert result["decision"] == "answer" and result["language"].startswith("sk"), result
    assert "14:00" in result["replyBody"] and check(result)["valid"], (result, check(result))


def test_availability_question_is_escalated():
    result = ask("Do you have a free double room on 5 May 2027?")
    assert (result["decision"], result.get("reason")) == ("escalate", "availabilityOrBooking"), result


def test_question_outside_the_rules_is_escalated():
    result = ask("Do you offer an airport transfer from Vienna?")
    assert result["decision"] == "escalate", result


def test_festival_price_passes_the_check():
    result = ask("How much is a one-bedroom room for the night of 5 May 2027?")
    assert result["decision"] == "answer", result
    assert check(result)["valid"], (result, check(result))
    assert "106.80" in result["replyBody"] or "106,80" in result["replyBody"], result


def test_breakfast_fee_from_the_rules_passes_the_check():  # contract 0.1.1
    result = ask("How much does breakfast cost?")
    assert result["decision"] == "answer" and "12" in result["replyBody"], result
    assert check(result)["valid"], (result, check(result))


@pytest.mark.skipif(not os.environ.get("TILIA_GMAIL_APP_PASSWORD"), reason="Gmail settings not in the environment")
def test_gmail_login_and_search_without_changes():
    from inquiry_processing.mailbox import GmailMailbox
    senders = [os.environ["TILIA_CONFIGURED_SENDER"].lower(), os.environ["TILIA_MONITORING_SENDER"].lower()]
    emails = GmailMailbox(os.environ["TILIA_GMAIL_ADDRESS"], os.environ["TILIA_GMAIL_APP_PASSWORD"], senders).unread()
    assert all(email.sender in senders for email in emails)


@pytest.mark.skipif(not os.environ.get("TILIA_MONITORING_PASSWORD"), reason="monitoring settings not in the environment")
def test_monitoring_mailbox_login_without_changes():  # centrum.sk SMTP and IMAP (ADR-004 amendment 1)
    import imaplib
    import smtplib
    import ssl
    sender, password = os.environ["TILIA_MONITORING_SENDER"], os.environ["TILIA_MONITORING_PASSWORD"]
    tls = ssl.create_default_context()
    with smtplib.SMTP_SSL(os.environ.get("TILIA_MONITORING_SMTP_HOST", "smtp.centrum.sk"), 465, context=tls, timeout=30) as smtp:
        smtp.login(sender, password)
    imap = imaplib.IMAP4_SSL(os.environ.get("TILIA_MONITORING_IMAP_HOST", "imap.centrum.sk"), 993, ssl_context=tls, timeout=30)
    try:
        imap.login(sender, password)
        assert imap.select("INBOX", readonly=True)[0] == "OK"
        status, _ = imap.uid("search", None, "UNSEEN", "SINCE", "01-Jan-2026")
        assert status == "OK"  # the search used to find test replies (centrum.sk has no HEADER search)
    finally:
        imap.logout()
