"""Configuration Editor and Reader (AC-ConfigurationEditorAndReader).

Owns the rule set (DO-InquiryResponseRules, stored as ART-InquiryResponseRulesFileJSON) and the change history
(DO-RuleChangeHistory, stored as ART-RuleChangeHistoryFile). Other components never touch these files directly.
"""

import json
import os
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock

PRICING_SETTINGS_ID = "pricing-settings"


class NotFound(Exception):
    """No rule with this id; also raised for the system section, which is not a rule (BR-007)."""


class ChangedMeanwhile(Exception):
    """The stored version differs from the version the user loaded (BR-009)."""

    def __init__(self, current: dict):
        super().__init__("changed meanwhile")
        self.current_version = current["version"]
        self.changed_by = current["lastModifiedBy"]
        self.changed_at = current["lastModifiedAt"]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class RuleStore:
    def __init__(self, rules_file: Path, history_file: Path, initial_rules_file: Path):
        self.rules_file = rules_file
        self.history_file = history_file
        self.initial_rules_file = initial_rules_file
        self._lock = RLock()

    @contextmanager
    def locked(self):
        """Hold the store for a read-check-write sequence of the caller (e.g. validation before saving)."""
        with self._lock:
            yield

    # --- reading ---

    def list_rules(self, category: str | None = None) -> list[dict]:
        rules = self._read()["rules"]
        return [rule for rule in rules if category is None or rule["category"] == category]

    def get_rule(self, rule_id: str) -> dict:
        for rule in self._read()["rules"]:
            if rule["id"] == rule_id:
                return rule
        raise NotFound(rule_id)

    def get_pricing_settings(self) -> dict:
        return self._read()["pricingSettings"]

    def list_history(self, rule_id: str | None = None) -> list[dict]:
        if not self.history_file.exists():
            return []
        with self.history_file.open(encoding="utf-8") as lines:
            entries = [json.loads(line) for line in lines if line.strip()]
        return [entry for entry in reversed(entries) if rule_id is None or entry["ruleId"] == rule_id]

    # --- changing ---

    def create_rule(self, content: dict, user: str) -> dict:
        with self._lock:
            data = self._read()
            rule = {"id": uuid.uuid4().hex[:12], **content, "version": 1,
                    "lastModifiedBy": user, "lastModifiedAt": now_utc()}
            data["rules"].append(rule)
            self._write(data)
            self._record(user, "created", rule["id"], rule["category"], None, rule)
            return rule

    def update_rule(self, rule_id: str, content: dict, expected_version: int, user: str) -> dict:
        with self._lock:
            data = self._read()
            index, current = self._find(data, rule_id)
            if current["version"] != expected_version:
                raise ChangedMeanwhile(current)
            rule = {"id": rule_id, **content, "version": current["version"] + 1,
                    "lastModifiedBy": user, "lastModifiedAt": now_utc()}
            data["rules"][index] = rule
            self._write(data)
            self._record(user, "updated", rule_id, rule["category"], current, rule)
            return rule

    def delete_rule(self, rule_id: str, expected_version: int, user: str) -> None:
        with self._lock:
            data = self._read()
            index, current = self._find(data, rule_id)
            if current["version"] != expected_version:
                raise ChangedMeanwhile(current)
            del data["rules"][index]
            self._write(data)
            self._record(user, "deleted", rule_id, current["category"], current, None)

    def update_pricing_settings(self, values: dict, expected_version: int, user: str) -> dict:
        with self._lock:
            data = self._read()
            current = data["pricingSettings"]
            if current["version"] != expected_version:
                raise ChangedMeanwhile(current)
            settings = {**values, "version": current["version"] + 1,
                        "lastModifiedBy": user, "lastModifiedAt": now_utc()}
            data["pricingSettings"] = settings
            self._write(data)
            self._record(user, "updated", PRICING_SETTINGS_ID, "pricing_settings", current, settings)
            return settings

    # --- files ---

    @staticmethod
    def _find(data: dict, rule_id: str) -> tuple[int, dict]:
        for index, rule in enumerate(data["rules"]):
            if rule["id"] == rule_id:
                return index, rule
        raise NotFound(rule_id)

    def _read(self) -> dict:
        with self._lock:
            if not self.rules_file.exists():
                self._initialize()
            return json.loads(self.rules_file.read_text(encoding="utf-8"))

    def _initialize(self) -> None:
        initial = {}
        if self.initial_rules_file.exists():
            initial = json.loads(self.initial_rules_file.read_text(encoding="utf-8"))
        rules = initial.get("rules", [])
        self._write({
            "rules": rules,
            # A new rule set allows no price increase until the manager sets it (BR-014).
            "pricingSettings": {"eventPricingWindowDays": 0, "maximumEventPriceIncreasePercent": 0,
                                "version": 1, "lastModifiedBy": None, "lastModifiedAt": None},
            "system": initial.get("system", {}),
        })
        # Initial rules are created like any other rule, so each has its history entry (BR-010).
        for rule in rules:
            self._record(rule["lastModifiedBy"], "created", rule["id"], rule["category"], None, rule)

    def _write(self, data: dict) -> None:
        # Write a complete new file and swap it in, so readers never see a partial rule set (QR-002).
        self.rules_file.parent.mkdir(parents=True, exist_ok=True)
        handle, temp_name = tempfile.mkstemp(dir=self.rules_file.parent, prefix=".rules-", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as temp:
                json.dump(data, temp, ensure_ascii=False, indent=2)
                temp.flush()
                os.fsync(temp.fileno())
            os.replace(temp_name, self.rules_file)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise

    def _record(self, user: str, action: str, rule_id: str, category: str, old: dict | None, new: dict | None) -> None:
        entry = {"id": uuid.uuid4().hex[:12], "changedAt": now_utc(), "changedBy": user, "action": action,
                 "ruleId": rule_id, "category": category, "oldValue": old, "newValue": new}
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        with self.history_file.open("a", encoding="utf-8") as history:
            history.write(json.dumps(entry, ensure_ascii=False) + "\n")
            history.flush()
            os.fsync(history.fileno())
