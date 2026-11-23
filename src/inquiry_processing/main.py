"""Start the email assistant: check the mailbox every 15 seconds (QR-004).

Run with: python -m inquiry_processing.main
"""

import logging
import time

from inquiry_processing.application import InquiryProcessing
from inquiry_processing.contract import Contract
from inquiry_processing.language_model import ClaudeLanguageModel
from inquiry_processing.mailbox import GmailMailbox, MailboxUnavailable
from inquiry_processing.records import Records
from inquiry_processing.settings import Settings
from inquiry_processing.status import StatusBoard, serve


def build(settings: Settings) -> InquiryProcessing:
    contract = Contract(settings.contracts_dir)
    return InquiryProcessing(
        mailbox=GmailMailbox(settings.gmail_address, settings.gmail_app_password,
                             [settings.configured_sender, settings.monitoring_sender]),
        language_model=ClaudeLanguageModel(contract, settings.claude_model),
        records=Records(settings.records_file),
        contract=contract,
        rules_file=settings.rules_file,
        configured_sender=settings.configured_sender,
        monitoring_sender=settings.monitoring_sender,
        timezone_name=settings.timezone,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = Settings.from_env()
    board = StatusBoard()
    serve(board, settings.status_port)  # status interface for the monitoring (ADR-007)
    processing = build(settings)
    log = logging.getLogger("inquiry_processing")
    log.info("Email assistant started; checking every %d seconds.", settings.poll_seconds)
    while True:
        try:
            processing.check_mailbox()
            board.record(ok=True)
        except MailboxUnavailable as error:
            log.warning("Mailbox unavailable, trying again at the next check: %s", error)
            board.record(ok=False, error=str(error))
        except Exception as error:  # keep running; the next check starts fresh
            log.exception("Mailbox check failed")
            board.record(ok=False, error=type(error).__name__)
        time.sleep(settings.poll_seconds)


if __name__ == "__main__":
    main()
