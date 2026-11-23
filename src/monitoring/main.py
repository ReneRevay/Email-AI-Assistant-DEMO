"""Start the monitoring of the email assistant.

Run with: python -m monitoring.main
"""

import json
import logging
import time

from monitoring.application import Monitoring
from monitoring.contract import Contract
from monitoring.mailbox import CentrumMailbox
from monitoring.network_client import NetworkClient
from monitoring.settings import Settings


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = Settings.from_env()
    contract = Contract(settings.contracts_dir)
    monitoring = Monitoring(
        config=json.loads(settings.config_file.read_text(encoding="utf-8")),
        network_client=NetworkClient(settings.status_url, contract),
        mailbox=CentrumMailbox(settings.monitoring_sender, settings.monitoring_password, settings.smtp_host,
                               settings.smtp_port, settings.imap_host, settings.imap_port),
        contract=contract,
        rules_file=settings.rules_file,
        monitoring_sender=settings.monitoring_sender,
        assistant_address=settings.assistant_address,
        alert_recipient=settings.alert_recipient,
        timezone_name=settings.timezone,
    )
    parameters = monitoring.parameters
    logging.getLogger("monitoring").info(
        "Monitoring started: status check every %d s, test email every %d s, reply limit %d s.",
        parameters["statusCheckIntervalSeconds"], parameters["testIntervalSeconds"], parameters["replyTimeLimitSeconds"])
    while True:
        try:
            monitoring.tick()
        except Exception:  # keep monitoring; the next tick starts fresh
            logging.getLogger("monitoring").exception("Monitoring tick failed")
        time.sleep(1)


if __name__ == "__main__":
    main()
