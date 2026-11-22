"""Runtime settings, read from environment variables (ADR-002)."""

import os
import secrets
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    rules_file: Path  # ART-InquiryResponseRulesFileJSON
    history_file: Path  # ART-RuleChangeHistoryFile
    initial_rules_file: Path  # content of a new rule set
    users_file: Path  # mock-up users (ADR-001), never committed (QR-003)
    session_secret: str

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = Path(os.environ.get("TILIA_DATA_DIR", "data"))
        return cls(
            rules_file=data_dir / "rules.json",
            history_file=data_dir / "change-history.jsonl",
            initial_rules_file=Path(os.environ.get("TILIA_INITIAL_RULES", "config/rules.initial.json")),
            users_file=Path(os.environ.get("TILIA_USERS_FILE", "config/users.json")),
            # Without a configured secret, sessions end when the app restarts.
            session_secret=os.environ.get("TILIA_SESSION_SECRET") or secrets.token_urlsafe(32),
        )
