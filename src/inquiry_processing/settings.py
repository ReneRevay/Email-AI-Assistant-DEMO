"""Settings from environment variables; secrets and addresses come from .env (QR-005, ADR-004, ADR-005)."""

import os
from dataclasses import dataclass
from pathlib import Path

REQUIRED = ["TILIA_GMAIL_ADDRESS", "TILIA_GMAIL_APP_PASSWORD", "TILIA_CONFIGURED_SENDER", "TILIA_MONITORING_SENDER"]


@dataclass(frozen=True)
class Settings:
    gmail_address: str
    gmail_app_password: str
    configured_sender: str  # inquiry emails (BR-016)
    monitoring_sender: str  # monitoring test emails (BR-025)
    rules_file: Path  # ART-InquiryResponseRulesFileJSON, read-only (INT-004)
    records_file: Path  # ART-ProcessedEmailsSQLite
    contracts_dir: Path
    claude_model: str = "sonnet"
    poll_seconds: int = 15  # QR-004
    timezone: str = "Europe/Bratislava"  # decides "today" for BR-020
    status_port: int = 8080  # AI-InquiryProcessingStatus, Docker network only (ADR-007)

    @classmethod
    def from_env(cls) -> "Settings":
        missing = [name for name in REQUIRED if not os.environ.get(name)]
        if missing:
            raise RuntimeError(f"Missing settings in .env: {', '.join(missing)}")
        return cls(
            gmail_address=os.environ["TILIA_GMAIL_ADDRESS"],
            gmail_app_password="".join(os.environ["TILIA_GMAIL_APP_PASSWORD"].split()),
            configured_sender=os.environ["TILIA_CONFIGURED_SENDER"].strip().lower(),
            monitoring_sender=os.environ["TILIA_MONITORING_SENDER"].strip().lower(),
            rules_file=Path(os.environ.get("TILIA_RULES_FILE", "data/rules.json")),
            records_file=Path(os.environ.get("TILIA_RECORDS_FILE", "data/processed-emails.sqlite")),
            contracts_dir=Path(os.environ.get("TILIA_CONTRACTS_DIR", "spec/contracts/approved")),
            claude_model=os.environ.get("TILIA_CLAUDE_MODEL", "sonnet"),
            poll_seconds=int(os.environ.get("TILIA_POLL_SECONDS", "15")),
            timezone=os.environ.get("TILIA_TIMEZONE", "Europe/Bratislava"),
            status_port=int(os.environ.get("TILIA_STATUS_PORT", "8080")),
        )
