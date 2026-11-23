"""Mailbox Client (AC-MailboxClient) realized with Gmail over IMAP and SMTP (ADR-004, INT-006).

Only emails from the configured and the monitoring sender are ever fetched (BR-016); fetching does not mark them
as read.
"""

import imaplib
import re
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime

NEEDS_REVIEW = "Needs review"


class MailboxUnavailable(Exception):
    """Gmail could not be reached or refused the operation (BR-026)."""


@dataclass(frozen=True)
class InboundEmail:
    uid: str
    message_id: str
    sender: str
    subject: str
    body: str
    received_at: datetime


def parse_message(uid: str, raw: bytes) -> InboundEmail:
    message = BytesParser(policy=policy.default).parsebytes(raw)
    part = message.get_body(preferencelist=("plain", "html"))
    body = part.get_content() if part else ""
    if part is not None and part.get_content_type() == "text/html":
        body = re.sub(r"<[^>]+>", " ", body)
    try:
        received_at = parsedate_to_datetime(message["Date"]).astimezone(timezone.utc)
    except (TypeError, ValueError):
        received_at = datetime.now(timezone.utc)
    return InboundEmail(
        uid=uid,
        message_id=(message["Message-ID"] or f"<gmail-uid-{uid}>").strip(),
        sender=parseaddr(message["From"] or "")[1].strip().lower(),
        subject=(message["Subject"] or "").strip(),
        body=body.strip(),
        received_at=received_at,
    )


def build_message(sender: str, reply: dict) -> EmailMessage:
    """ReplyEmail -> email message, plain text UTF-8 (D-6)."""
    message = EmailMessage()
    message["From"] = sender
    message["To"] = reply["to"]
    message["Subject"] = reply["subject"]
    message["In-Reply-To"] = reply["inReplyTo"]
    message["References"] = reply["references"]
    message.set_content(reply["body"], charset="utf-8")
    return message


class GmailMailbox:
    def __init__(self, address: str, app_password: str, senders: list[str]):
        self.address = address
        self.app_password = app_password
        self.senders = senders
        self.tls = ssl.create_default_context()

    def _imap(self) -> imaplib.IMAP4_SSL:
        try:
            imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=self.tls, timeout=30)
            imap.login(self.address, self.app_password)
            if imap.select("INBOX")[0] != "OK":
                raise MailboxUnavailable("Could not open the inbox.")
            return imap
        except (imaplib.IMAP4.error, OSError) as error:
            raise MailboxUnavailable(f"IMAP: {error}") from None

    def unread(self) -> list[InboundEmail]:
        emails = []
        imap = self._imap()
        try:
            for sender in self.senders:
                status, data = imap.uid("search", None, "UNSEEN", "FROM", f'"{sender}"')
                if status != "OK":
                    raise MailboxUnavailable("Could not search the inbox.")
                for uid in data[0].split():
                    status, parts = imap.uid("fetch", uid, "(BODY.PEEK[])")
                    raw = next((part[1] for part in parts if isinstance(part, tuple)), None)
                    if status == "OK" and raw is not None:
                        email = parse_message(uid.decode(), raw)
                        if email.sender in self.senders:  # FROM search also matches parts of addresses
                            emails.append(email)
        except (imaplib.IMAP4.error, OSError) as error:
            raise MailboxUnavailable(f"IMAP: {error}") from None
        finally:
            imap.logout()
        return emails

    def mark_read(self, uid: str) -> None:
        self._store(uid, "+FLAGS", r"(\Seen)")

    def label_needs_review(self, uid: str) -> None:
        self._store(uid, "+X-GM-LABELS", f'("{NEEDS_REVIEW}")')

    def _store(self, uid: str, item: str, value: str) -> None:
        imap = self._imap()
        try:
            if imap.uid("store", uid, item, value)[0] != "OK":
                raise MailboxUnavailable(f"Could not update email {uid}.")
        except (imaplib.IMAP4.error, OSError) as error:
            raise MailboxUnavailable(f"IMAP: {error}") from None
        finally:
            imap.logout()

    def send(self, reply: dict) -> None:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=self.tls, timeout=30) as smtp:
                smtp.login(self.address, self.app_password)
                refused = smtp.send_message(build_message(self.address, reply))
        except (smtplib.SMTPException, OSError) as error:
            raise MailboxUnavailable(f"SMTP: {error}") from None
        if refused:
            raise MailboxUnavailable(f"Gmail refused delivery to {', '.join(refused)}.")
