"""Unit tests of the Claude call (inquiry_processing/language_model.py); the CLI itself is replaced."""

import json
import subprocess
from pathlib import Path

import pytest

from inquiry_processing import language_model as module
from inquiry_processing.contract import Contract
from inquiry_processing.language_model import ClaudeLanguageModel, LanguageModelUnavailable

CONTRACT = Contract(Path(__file__).resolve().parents[2] / "spec/contracts/approved")
REQUEST = {"answeredOn": "2027-04-20", "email": {"subject": "Q", "body": "When can I check in?"},
           "rules": [{"id": "r1", "category": "hotel_information", "title": "Check-in", "text": "From 14:00."}],
           "pricingSettings": {"eventPricingWindowDays": 0, "maximumEventPriceIncreasePercent": 0}}
ANSWER = {"decision": "answer", "language": "en", "replyBody": "Check-in is from 14:00.",
          "automaticReplyNotice": "This reply was generated automatically.", "usedRuleIds": ["r1"], "quotedPrices": []}


@pytest.fixture
def cli(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        output = calls_output.pop(0)
        if isinstance(output, Exception):
            raise output
        return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

    calls_output = []
    monkeypatch.setattr(module.shutil, "which", lambda name: "claude")
    monkeypatch.setattr(module.subprocess, "run", fake_run)
    return calls, calls_output


def test_call_has_no_tools_and_fixed_instructions(cli):  # D-4, ADR-005
    calls, outputs = cli
    outputs.append(json.dumps({"is_error": False, "structured_output": ANSWER}))
    assert ClaudeLanguageModel(CONTRACT).prepare_reply(REQUEST) == ANSWER
    command, kwargs = calls[0]
    assert command[command.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in command and "--no-session-persistence" in command
    assert command[command.index("--system-prompt") + 1] == module.INSTRUCTIONS
    assert json.loads(command[command.index("--json-schema") + 1])["properties"]["decision"]["enum"] == ["answer", "escalate"]
    assert json.loads(kwargs["input"]) == REQUEST


def test_result_text_is_used_when_there_is_no_structured_output(cli):
    _, outputs = cli
    outputs.append(json.dumps({"is_error": False, "result": json.dumps(ANSWER)}))
    assert ClaudeLanguageModel(CONTRACT).prepare_reply(REQUEST) == ANSWER


@pytest.mark.parametrize("output", [
    json.dumps({"is_error": True, "result": "rate limited"}),
    "not json at all",
    json.dumps({"is_error": False, "result": "Check-in is from 14:00."}),
    json.dumps({"is_error": False, "structured_output": {**ANSWER, "usedRuleIds": []}}),
    json.dumps({"is_error": False, "structured_output": {"decision": "maybe"}}),
    subprocess.TimeoutExpired("claude", 180),
])
def test_unusable_answers_count_as_unavailable(cli, output):  # BR-026
    _, outputs = cli
    outputs.append(output)
    with pytest.raises(LanguageModelUnavailable):
        ClaudeLanguageModel(CONTRACT).prepare_reply(REQUEST)


def test_missing_cli_counts_as_unavailable(monkeypatch):
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    with pytest.raises(LanguageModelUnavailable):
        ClaudeLanguageModel(CONTRACT).prepare_reply(REQUEST)


def test_fields_of_the_other_variant_are_dropped_before_the_contract_check(cli):
    _, outputs = cli
    escalation = {"decision": "escalate", "reason": "availabilityOrBooking", "explanation": "Asks for a free room."}
    outputs.append(json.dumps({"is_error": False, "structured_output": {**escalation, "language": "en", "quotedPrices": []}}))
    assert ClaudeLanguageModel(CONTRACT).prepare_reply(REQUEST) == escalation
