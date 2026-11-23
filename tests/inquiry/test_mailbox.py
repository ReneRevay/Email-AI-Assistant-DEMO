"""Unit tests of the email format of the Mailbox Client (inquiry_processing/mailbox.py)."""

from email import policy
from email.parser import BytesParser

from inquiry_processing.mailbox import build_message, parse_message

RAW = "\r\n".join([
    "From: Guest Name <Guest@Example.com>",
    "To: hotel@example.com",
    "Subject: Breakfast",
    "Message-ID: <abc@example.com>",
    "Date: Tue, 20 Apr 2027 10:00:00 +0200",
    "Content-Type: text/plain; charset=utf-8",
    "Content-Transfer-Encoding: 8bit",
    "",
    "Kedy sa podávajú raňajky?",
    "",
]).encode("utf-8")


def test_inbound_email_is_parsed():
    email = parse_message("7", RAW)
    assert (email.uid, email.message_id, email.sender, email.subject) == ("7", "<abc@example.com>", "guest@example.com", "Breakfast")
    assert email.body == "Kedy sa podávajú raňajky?"
    assert email.received_at.isoformat() == "2027-04-20T08:00:00+00:00"


def test_missing_message_id_gets_a_stable_id():
    email = parse_message("9", RAW.replace(b"Message-ID: <abc@example.com>\r\n", b""))
    assert email.message_id == "<gmail-uid-9>"


def test_reply_is_plain_utf8_text_in_the_guest_thread():  # D-6
    reply = {"kind": "automaticReply", "to": "guest@example.com", "subject": "Re: Breakfast",
             "inReplyTo": "<abc@example.com>", "references": "<abc@example.com>",
             "body": "Raňajky sú od 7:00.\n\nTáto odpoveď bola vytvorená automaticky.\n\nHotel Tilia"}
    message = BytesParser(policy=policy.default).parsebytes(build_message("hotel@example.com", reply).as_bytes())
    assert (message["To"], message["Subject"], message["In-Reply-To"], message["References"]) == (
        "guest@example.com", "Re: Breakfast", "<abc@example.com>", "<abc@example.com>")
    assert message.get_content_type() == "text/plain" and message.get_content_charset() == "utf-8"
    assert message.get_content().strip().endswith("Hotel Tilia")
