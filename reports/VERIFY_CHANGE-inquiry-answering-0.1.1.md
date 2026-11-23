# VERIFY_CHANGE – inquiry answering, IFC-InquiryProcessing 0.1.1 (2026-11-23)

## Pochopenie úlohy

Verify the inquiry answering slice (WP-DeployAutomatedInquiryHandling) end to end: specification, approved contract,
code, tests, container and the real test with Gmail and Claude. This report changes no specification, contract,
code, test or decision.

## Režim a specification baseline

Mode: VERIFY_CHANGE · Change: R-AnswerStandardInquiriesAutomatically and related requirements ·
Specification: baseline 0.2.0 + inquiry answering (c8fc6f0) · Architecture baseline: B-01 ·
Approved contracts: IFC-InquiryProcessing 0.1.1, API-RuleManagement 0.1.1 · Code: commit 499bf5c · AI rules 4.0

## Použité autoritatívne vstupy

`spec/manifest.yaml` and the files it registers; `spec/contracts/approved/*`; ADR-001…ADR-006 (Accepted, ADR-004 with
amendment 1); `src/inquiry_processing/`, `tests/`, `Dockerfile.inquiry`, `docker-compose.yml`; image
`tilia/inquiry-processing:0.1.1`; volume `tilia-sdd_inquiry-data` (records of the real test).

## Validation results

| # | Check (AI rules ch. 11) | Result | Evidence |
|---|---|---|---|
| 1 | Syntax and schema of files | PASS | 29 YAML files parse; API-RuleManagement 0.1.0/0.1.1 valid OpenAPI 3.1; IFC-InquiryProcessing 0.1.0/0.1.1 valid JSON Schema 2020-12. |
| 2 | Every used ID exists | PASS | 207 IDs in spec, code and deployment files resolve to the model inventory or to elements marked `in_model: false`. |
| 3 | Traceability from requirement to test | PASS | The 5 requirements of the slice have 2–5 acceptance scenarios each, all run by `tests/acceptance/test_inquiry_answering.py`; `traceability.yaml` links components → modules → tests. |
| 4 | Service Realization and Application Usage | PASS | BS-HotelInquiryAnsweringService ← BP-ProcessCustomerHotelInquiries ← AS-InquiryProcessingService ← AC-InquiryProcessingApplication (service-realization.yaml, EA 39/40); the contract mapping names the same service for all 5 interfaces. |
| 5 | Component boundaries and dependencies | PASS | `tests/test_architecture.py`: application uses only mailbox, language model, validator, records, contract; mailbox, validator and records use no component; the email assistant imports nothing from rule configuration (rule set only through the file, INT-004). |
| 6 | Code matches the approved contract | PASS | Every request to the model, every model result, validation result, reply email and record is checked against IFC 0.1.1 at runtime (`contract.check`); tests validate them and the real rule set file against the schemas. The CLI's structured output gets a flattened guide schema (the CLI allows no top-level `oneOf`); fields of the other variant are dropped and the result is then checked strictly against `LanguageModelResult` – the contract is unchanged. |
| 7 | Scenarios and invariants covered | PASS | 15/15 scenarios pass. Invariants: BR-017 (one handling per email) – SC-010-01, retry test; BR-018 (only the rule set) – instructions + no tools + `rulesCited`; BR-021 (checked prices) – SC-008-03, 17 validator tests. |
| 8 | Deployable artifact matches the deployment context | PASS | Image `tilia/inquiry-processing:0.1.1` (ART-InquiryProcessingImage) with Claude Code CLI 2.1.302, user `tilia` (uid 1000, same as rule-config – F-2 closed); rule set mounted read-only at `/rules`, records in volume `/data` (ART-ProcessedEmailsSQLite); secrets only from `.env` (ignored by git, QR-005); the SLM container is not used (ADR-005). |
| 9 | ADR status and open questions | PASS | ADR-001…ADR-006 Accepted; contract decisions D-1…D-7 resolved (approval-ifc-0.1.0.yaml); 0.1.1 approved (approval-ifc-0.1.1.yaml). |
| 10 | Real AI service | PASS | 5 live tests against Claude (`pytest -m live`): Slovak question answered from the rules with the right rule cited; availability → `availabilityOrBooking`; airport transfer → `notCoveredByRules`; festival night 106.80 EUR and breakfast 12 EUR pass the validator. |
| 11 | Real mailbox end to end | PASS (human) | Rene Revay, 2026-11-23: emails from the configured sender (centrum.sk) to the Gmail mailbox – a standard question answered correctly, human review (escalation) as expected. Records: 3 emails, 1 answered, 2 escalated (`notCoveredByRules`), 0 failed attempts. The availability path was not part of the real test; it is covered by SC-009-01 and the live test. |

Test run: 114 passed (33 acceptance, 13 contract, 12 architecture, 56 unit); live tests on request.

## Findings and limitations

| ID | Finding | Status |
|---|---|---|
| F-5 | Crash window: a reply is sent before the email is marked as read and recorded. A crash exactly between sending and recording leaves the email unread without a record, so the guest would get a second reply (BR-017). Same kind as the accepted F-1 of rule management. | **Open – accept for the mock-up?** |
| F-6 | rule-config now creates the rule set at startup (found when a fresh volume left the email assistant without a rule set file). Slice 1 behaviour is otherwise unchanged; its 18 scenarios still pass. | Information |
| F-7 | During setup the Gmail app password, the Claude token and a centrum.sk password appeared in the working session (not in git). | Recommendation: revoke and recreate them after the presentation |
| F-8 | Records and logs contain guest email addresses and texts (DO-Emails and DO-EmailProcessingRecords are marked sensitive). | Information – mock-up only processes the team's own test accounts (ADR-004) |

## Impact analysis

```yaml
change:
  mode: "VERIFY_CHANGE"
  requirement: "R-AnswerStandardInquiriesAutomatically"
  specification_baseline: "0.2.0 + c8fc6f0"
  reason: "Verification of the inquiry answering slice before a new baseline"
affected: {} # verification changes nothing
open_questions: ["F-5"]
```

## Traceability summary

Goal → requirement → process → business service → application service → component → contract interface → module →
acceptance, contract, unit and live tests is complete for the slice (`traceability.yaml`, `contract-mapping-ifc-0.1.1.yaml`).

## Decision required / ADR

F-5: accept the crash window for the mock-up, or require recording before sending. Marking a new specification
baseline after this verification is a human decision.
