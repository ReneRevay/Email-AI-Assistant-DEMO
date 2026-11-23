# ADR-005 Claude through the Claude Code CLI instead of the on-premises small language model

## Status
Accepted (Rene Revay, 2026-11-23)

## Context
The architecture realizes the Small Language Model as an open-weight model (Qwen3 8B, EC-S04) in its own SLM
Container on the hotel's server, so guest emails stay inside the hotel. The mock-up has no hardware to run it.
The team has a Claude subscription and a long-lived Claude Code token for unattended use.

## Options
1. Claude through the Claude Code CLI (`claude -p`) inside the inquiry processing container, authenticated with the
   team's token from `.env`.
2. Run the open-weight model locally.
3. Claude through the API with a paid API key.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-23).

## Consequences
- Deviation from the model: the SLM Container and SLM Service are not used; the Small Language Model component keeps
  its responsibility (prepare a reply from the rule set only), so the on-premises model could replace Claude later.
- Privacy: inquiry emails and the rule set leave the hotel and are processed by an external service. Acceptable only
  for the mock-up because only the configured sender's emails are processed (ADR-004, QR-005).
- The reply depends on an external service; its unavailability is handled by BR-026 (retry, escalation after 3 failed attempts).
- Answers can differ between runs; the fixed checks of the Validator for Generated reply (BR-021) and the escalation
  rules keep wrong prices and unconfirmed information away from guests.

## Related elements
AC-SmallLanguageModel, NODE-SLMContainer, TS-SLMService, INT-007, R-UseVerifiedHotelInformation, BR-018, BR-021, QR-005
