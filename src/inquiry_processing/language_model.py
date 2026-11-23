"""Small Language Model (AC-SmallLanguageModel) realized by Claude through the Claude Code CLI (ADR-005).

The call has no tools (no web search, no file access) and fixed instructions; the answer must match the contract's
LanguageModelResult, otherwise it counts as unreadable (BR-026).
"""

import json
import os
import shutil
import subprocess
import tempfile

from inquiry_processing.contract import Contract

INSTRUCTIONS = """You prepare replies to email inquiries for Hotel Tilia.
You receive one JSON object: answeredOn (today's date), email (subject and body), rules (each with an id and a
category) and pricingSettings. Follow these instructions exactly:

1. Use only the information in "rules" and "pricingSettings". Do not use any other knowledge. You have no internet.
2. Never say whether rooms are available, and never accept, change or confirm bookings. If the email asks about the
   availability of rooms or wants to make or change a booking, return decision "escalate" with reason
   "availabilityOrBooking".
3. If the email cannot be answered completely and correctly from the rules, return decision "escalate" with reason
   "notCoveredByRules". If you are not sure what the guest wants, use reason "uncertain". Never give a partial answer.
   For an escalation, write a short explanation for the hotel staff in English.
4. Room prices: the base price per night of a room type is in its room_price rule. A night costs the base price
   increased by maximumEventPriceIncreasePercent (rounded to whole cents) only if the night lies between the start
   date and the end date of an event (both included) AND answeredOn is on or after the event's start date minus
   eventPricingWindowDays. Otherwise the night costs the base price.
5. List every price you write in replyBody in quotedPrices: roomType exactly as in its rule, firstNight and lastNight
   as the consecutive nights with that price (both null if the guest gave no dates), pricePerNightEur. Write prices
   in replyBody like "106.80 EUR". Any other money amount may only be one written in a rule you cite, e.g. a fee.
6. Reply in the language of the email; "language" is its IETF tag, e.g. "sk" or "en". replyBody is only the specific
   answer to the guest's question; it may start with a greeting but has no closing formula and no signature.
   automaticReplyNotice is one sentence in the same language saying that this reply was generated automatically.
7. usedRuleIds lists the ids of all rules your reply is based on.
"""


def cli_schema(contract: Contract) -> dict:
    """Guide for the CLI's structured output, which allows no oneOf at the top level: one object with the fields of
    both result variants. The contract's LanguageModelResult stays the authoritative check of every result."""
    standalone = contract.standalone_schema("LanguageModelResult")
    variants = [standalone["$defs"]["AnswerResult"], standalone["$defs"]["EscalationResult"]]
    properties = {}
    for variant in variants:
        properties.update(variant["properties"])
    properties["decision"] = {"enum": [variant["properties"]["decision"]["const"] for variant in variants]}
    definitions = {name: schema for name, schema in standalone["$defs"].items() if name not in ("AnswerResult", "EscalationResult")}
    return {"type": "object", "required": ["decision"], "additionalProperties": False,
            "properties": properties, "$defs": definitions}


class LanguageModelUnavailable(Exception):
    """The AI service could not be reached or its result could not be read (BR-026)."""


class ClaudeLanguageModel:
    def __init__(self, contract: Contract, model: str = "sonnet", timeout_seconds: int = 180):
        self.contract = contract
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.schema = json.dumps(cli_schema(contract))
        variants = contract.standalone_schema("LanguageModelResult")["$defs"]
        self.fields = {variants[name]["properties"]["decision"]["const"]: set(variants[name]["properties"])
                       for name in ("AnswerResult", "EscalationResult")}

    def command(self, claude_path: str) -> list[str]:
        return [claude_path, "-p", "--output-format", "json", "--model", self.model,
                "--tools", "", "--strict-mcp-config", "--no-session-persistence",
                "--system-prompt", INSTRUCTIONS, "--json-schema", self.schema]

    def prepare_reply(self, request: dict) -> dict:
        """LanguageModelRequest -> LanguageModelResult."""
        claude = shutil.which("claude")
        if claude is None:
            raise LanguageModelUnavailable("The Claude Code CLI is not installed.")
        with tempfile.TemporaryDirectory() as empty_dir:  # nothing to read even if a file tool slipped through
            try:
                completed = subprocess.run(self.command(claude), input=json.dumps(request, ensure_ascii=False),
                                           capture_output=True, text=True, encoding="utf-8", cwd=empty_dir,
                                           env=os.environ.copy(), timeout=self.timeout_seconds)
            except subprocess.TimeoutExpired:
                raise LanguageModelUnavailable(f"No answer within {self.timeout_seconds} seconds.") from None
        try:
            output = json.loads(completed.stdout)
        except json.JSONDecodeError:
            raise LanguageModelUnavailable(f"Unreadable CLI output (exit code {completed.returncode}): "
                                           f"{(completed.stderr or completed.stdout)[:300]}") from None
        if output.get("is_error"):
            raise LanguageModelUnavailable(f"AI service error: {str(output.get('result'))[:300]}")
        result = output.get("structured_output")
        if result is None:
            try:
                result = json.loads(output.get("result") or "")
            except json.JSONDecodeError:
                raise LanguageModelUnavailable("The AI result is not JSON.") from None
        if isinstance(result, dict) and result.get("decision") in self.fields:
            # the flattened CLI schema lets the model fill fields of the other variant; keep the chosen variant's
            result = {key: value for key, value in result.items() if key in self.fields[result["decision"]]}
        errors = self.contract.errors("LanguageModelResult", result)
        if errors:
            raise LanguageModelUnavailable(f"The AI result does not match the contract: {errors[0][:200]}")
        return result
