"""Unit tests of the Configuration Editor and Reader (store.py)."""

import json

import pytest

from rule_config import store as store_module
from rule_config.store import ChangedMeanwhile, NotFound, RuleStore
from tests.conftest import REPO

PRICE = {"category": "room_price", "roomType": "single", "basePricePerNightEur": 80}


@pytest.fixture
def store(settings):
    return RuleStore(settings.rules_file, settings.history_file, settings.initial_rules_file)


def test_new_rule_set_starts_without_price_increase(store):  # BR-014
    settings = store.get_pricing_settings()
    assert (settings["eventPricingWindowDays"], settings["maximumEventPriceIncreasePercent"]) == (0, 0)
    assert settings["lastModifiedBy"] is None


def test_new_rule_set_takes_the_system_section_from_the_initial_file(store, settings):
    store.list_rules()
    initial = json.loads(settings.initial_rules_file.read_text(encoding="utf-8"))
    assert json.loads(settings.rules_file.read_text(encoding="utf-8"))["system"] == initial["system"]


def test_create_sets_version_modifier_and_history(store):  # BR-010, BR-011
    rule = store.create_rule(PRICE, "manager1")
    assert (rule["version"], rule["lastModifiedBy"]) == (1, "manager1")
    [entry] = store.list_history()
    assert (entry["action"], entry["ruleId"], entry["oldValue"], entry["newValue"]) == ("created", rule["id"], None, rule)


def test_update_with_stale_version_changes_nothing(store):  # BR-009
    rule = store.create_rule(PRICE, "manager1")
    store.update_rule(rule["id"], {**PRICE, "basePricePerNightEur": 85}, 1, "manager2")
    with pytest.raises(ChangedMeanwhile) as conflict:
        store.update_rule(rule["id"], {**PRICE, "basePricePerNightEur": 90}, 1, "manager1")
    assert (conflict.value.current_version, conflict.value.changed_by) == (2, "manager2")
    assert store.get_rule(rule["id"])["basePricePerNightEur"] == 85
    assert len(store.list_history()) == 2


def test_delete_keeps_the_last_value_in_the_history(store):
    rule = store.create_rule(PRICE, "manager1")
    store.delete_rule(rule["id"], 1, "manager1")
    with pytest.raises(NotFound):
        store.get_rule(rule["id"])
    assert store.list_history()[0]["oldValue"] == rule


def test_changes_keep_the_system_section(store, settings):  # BR-007
    store.list_rules()
    before = json.loads(settings.rules_file.read_text(encoding="utf-8"))["system"]
    rule = store.create_rule(PRICE, "manager1")
    store.update_rule(rule["id"], PRICE, 1, "manager1")
    store.update_pricing_settings({"eventPricingWindowDays": 14, "maximumEventPriceIncreasePercent": 10}, 1, "manager1")
    assert json.loads(settings.rules_file.read_text(encoding="utf-8"))["system"] == before


def test_system_section_is_not_a_rule(store):  # BR-007
    with pytest.raises(NotFound):
        store.get_rule("system")


def test_pricing_settings_changes_are_recorded(store):  # BR-010 incl. pricing settings
    store.update_pricing_settings({"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 20}, 1, "manager1")
    [entry] = store.list_history("pricing-settings")
    assert (entry["category"], entry["newValue"]["eventPricingWindowDays"]) == ("pricing_settings", 21)


def test_failed_write_leaves_the_old_rule_set(store, settings, monkeypatch):  # QR-002
    rule = store.create_rule(PRICE, "manager1")
    before = settings.rules_file.read_text(encoding="utf-8")

    def broken_dump(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(store_module.json, "dump", broken_dump)
    with pytest.raises(OSError):
        store.update_rule(rule["id"], {**PRICE, "basePricePerNightEur": 99}, 1, "manager1")
    assert settings.rules_file.read_text(encoding="utf-8") == before
    assert list(settings.rules_file.parent.glob(".rules-*.tmp")) == []
    assert len(store.list_history()) == 1  # BR-010: a rejected change has no entry


def test_shipped_initial_rules_start_with_history_and_no_price_increase(settings):  # BR-010, BR-014
    shipped = REPO / "config" / "rules.initial.json"
    store = RuleStore(settings.rules_file, settings.history_file, shipped)
    rules = store.list_rules()
    initial = json.loads(shipped.read_text(encoding="utf-8"))
    assert rules == initial["rules"] and len(rules) > 0
    history = store.list_history()
    assert sorted(entry["ruleId"] for entry in history) == sorted(rule["id"] for rule in rules)
    assert {(entry["action"], entry["changedBy"]) for entry in history} == {("created", "initial-data")}
    pricing = store.get_pricing_settings()
    assert (pricing["eventPricingWindowDays"], pricing["maximumEventPriceIncreasePercent"]) == (0, 0)


def test_app_creates_the_rule_set_at_startup(app, settings):  # INT-004: the email assistant can read it at once
    assert settings.rules_file.exists()
