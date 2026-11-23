"""Settings: only the monitoring's own secrets and addresses come from the environment (D-7, QR-008)."""

import os
from dataclasses import dataclass
from pathlib import Path

REQUIRED = ["TILIA_MONITORING_SENDER", "TILIA_MONITORING_PASSWORD", "TILIA_ASSISTANT_ADDRESS", "TILIA_ALERT_RECIPIENT"]


@dataclass(frozen=True)
class Settings:
    monitoring_sender: str
    monitoring_password: str
    assistant_address: str  # the email assistant's mailbox that receives the test emails
    alert_recipient: str
    config_file: Path  # ART-MonitoringConfigurationFileJSON
    rules_file: Path  # read-only, system section only (INT-013)
    contracts_dir: Path
    status_url: str = "http://inquiry-processing:8080/status"
    smtp_host: str = "smtp.centrum.sk"
    smtp_port: int = 465
    imap_host: str = "imap.centrum.sk"
    imap_port: int = 993
    timezone: str = "Europe/Bratislava"

    @classmethod
    def from_env(cls) -> "Settings":
        missing = [name for name in REQUIRED if not os.environ.get(name)]
        if missing:
            raise RuntimeError(f"Missing settings in .env: {', '.join(missing)}")
        return cls(
            monitoring_sender=os.environ["TILIA_MONITORING_SENDER"].strip().lower(),
            monitoring_password=os.environ["TILIA_MONITORING_PASSWORD"],
            assistant_address=os.environ["TILIA_ASSISTANT_ADDRESS"].strip().lower(),
            alert_recipient=os.environ["TILIA_ALERT_RECIPIENT"].strip(),
            config_file=Path(os.environ.get("TILIA_MONITORING_CONFIG", "config/monitoring.json")),
            rules_file=Path(os.environ.get("TILIA_RULES_FILE", "data/rules.json")),
            contracts_dir=Path(os.environ.get("TILIA_CONTRACTS_DIR", "spec/contracts/approved")),
            status_url=os.environ.get("TILIA_STATUS_URL", "http://inquiry-processing:8080/status"),
            smtp_host=os.environ.get("TILIA_MONITORING_SMTP_HOST", "smtp.centrum.sk"),
            smtp_port=int(os.environ.get("TILIA_MONITORING_SMTP_PORT", "465")),
            imap_host=os.environ.get("TILIA_MONITORING_IMAP_HOST", "imap.centrum.sk"),
            imap_port=int(os.environ.get("TILIA_MONITORING_IMAP_PORT", "993")),
            timezone=os.environ.get("TILIA_TIMEZONE", "Europe/Bratislava"),
        )
