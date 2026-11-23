"""MailBox Client (version for monitoring) (AC-MailBoxClientVersionForMonitoring).

The monitoring sender's own mailbox at centrum.sk over SMTP and IMAP (ADR-004 amendment 1), separate from the email
assistant's mailbox client. It only ever reads replies to its own test emails.
"""

import imaplib
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import format_datetime, make_msgid, parsedate_to_datetime


class MonitoringMailboxUnavailable(Exception):
    """The monitoring mailbox could not be reached or refused the operation."""


@dataclass(frozen=True)
class Reply:
    body: str
    received_at: datetime


def new_message_id(sender: str) -> str:
    return make_msgid(idstring="tilia-monitoring", domain=sender.split("@")[-1])


def build_message(email: dict) -> EmailMessage:
    """TestEmail or AlertEmail -> plain-text UTF-8 message."""
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = email["from"], email["to"], email["subject"]
    if "messageId" in email:
        message["Message-ID"] = email["messageId"]
    message["Date"] = format_datetime(datetime.now(timezone.utc))
    message.set_content(email["body"], charset="utf-8")
    return message


def parse_reply(raw: bytes) -> Reply:
    message = BytesParser(policy=policy.default).parsebytes(raw)
    part = message.get_body(preferencelist=("plain", "html"))
    try:
        received_at = parsedate_to_datetime(message["Date"]).astimezone(timezone.utc)
    except (TypeError, ValueError):
        received_at = datetime.now(timezone.utc)
    return Reply(body=part.get_content() if part else "", received_at=received_at)


class CentrumMailbox:
    def __init__(self, address: str, password: str, smtp_host: str, smtp_port: int, imap_host: str, imap_port: int):
        self.address, self.password = address, password
        self.smtp_host, self.smtp_port, self.imap_host, self.imap_port = smtp_host, smtp_port, imap_host, imap_port
        self.tls = ssl.create_default_context()

    def send(self, email: dict) -> None:
        try:
            with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, context=self.tls, timeout=30) as smtp:
                smtp.login(self.address, self.password)
                refused = smtp.send_message(build_message(email))
        except (smtplib.SMTPException, OSError) as error:
            raise MonitoringMailboxUnavailable(f"SMTP: {error}") from None
        if refused:
            raise MonitoringMailboxUnavailable(f"refused: {', '.join(refused)}")

    def find_reply(self, message_id: str, since: datetime) -> Reply | None:
        """The reply whose In-Reply-To is message_id, or None. centrum.sk supports no HEADER search, so unread
        emails since the test's day are searched and their In-Reply-To is compared here. A found reply, and late
        replies to earlier test emails, are marked as read (housekeeping)."""
        try:
            imap = imaplib.IMAP4_SSL(self.imap_host, self.imap_port, ssl_context=self.tls, timeout=30)
            try:
                imap.login(self.address, self.password)
                imap.select("INBOX")
                status, data = imap.uid("search", None, "UNSEEN", "SINCE", since.strftime("%d-%b-%Y"))
                found = None
                for uid in (data[0].split() if status == "OK" and data and data[0] else []):
                    in_reply_to = self._in_reply_to(imap, uid)
                    if in_reply_to == message_id:
                        status, parts = imap.uid("fetch", uid, "(BODY.PEEK[])")
                        raw = next((part[1] for part in parts if isinstance(part, tuple)), None)
                        found = parse_reply(raw) if raw else None
                    if in_reply_to == message_id or "tilia-monitoring" in in_reply_to:
                        imap.uid("store", uid, "+FLAGS", r"(\Seen)")
                return found
            finally:
                imap.logout()
        except (imaplib.IMAP4.error, OSError) as error:
            raise MonitoringMailboxUnavailable(f"IMAP: {error}") from None

    @staticmethod
    def _in_reply_to(imap: imaplib.IMAP4_SSL, uid: bytes) -> str:
        status, parts = imap.uid("fetch", uid, "(BODY.PEEK[HEADER.FIELDS (IN-REPLY-TO)])")
        raw = next((part[1] for part in parts if isinstance(part, tuple)), b"")
        header = BytesParser(policy=policy.default).parsebytes(raw)
        return (header["In-Reply-To"] or "").strip()
