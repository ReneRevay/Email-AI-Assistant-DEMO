# DESIGN_CONTRACT – IFC-InquiryProcessing 0.1.0 (2026-11-23)

## Pochopenie úlohy

Design the interface contract of the inquiry processing for the approved inquiry answering slice. The slice has no
HTTP API; its interfaces are the rule set file, the language model, the validator, the reply email and the email
processing record. The contract is **proposed**; only a human can approve it.

## Režim a specification baseline

Mode: DESIGN_CONTRACT · Change: R-AnswerStandardInquiriesAutomatically and related requirements ·
Specification: baseline 0.2.0 + approved inquiry answering spec (commit c8fc6f0) · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- `spec/requirements/*.yaml` (R-AnswerStandardInquiriesAutomatically, R-UseVerifiedHotelInformation,
  R-EscalateRequestsRequiringHumanReview, R-AIAdjustedPricesMustNeverSupersetStaffBasePrices, R-AnswerMonitoringTestEmail;
  BR-007, BR-012, BR-016…BR-027), `spec/application/*.yaml` (INT-004…INT-008, DO-EmailProcessingRecords), stories US-007…US-011
- ADR-002…ADR-006 (Accepted); approved contract API-RuleManagement 0.1.1 (schemas reused)
- Views B-01: application-cooperation (EA 33) – flows "emails body for response generation", "generated response",
  "generated replies to validate", "validation result"

Interface type: in-process and file interfaces plus an outgoing email – not HTTP and not events (INT-004…INT-008).

## Chýbajúce informácie alebo rozpory

**Resolved by Rene Revay, 2026-11-23:** D-1, D-3, D-5 (→ contract design profile `non_http`), D-6, D-7 as
recommended · D-2: the language model writes only the specific reply plus a one-sentence notice in the guest's
language (`automaticReplyNotice`); the email assistant always appends the notice and the signature "Hotel Tilia"
(a code-written notice was considered and dropped because code cannot write it in every guest language) ·
D-4: as recommended, plus fixed instructions in the contract, the model call runs without tools, and every answer
cites the ids of the rules it used (`usedRuleIds`, validator check `rulesCited`). The tables below show the state
before the decisions.

The specification does not settle the following. The contract contains the recommended option; it must not be
approved before each is answered (approval gate, AI rules ch. 9).

| ID | Open point | AI recommendation in the contract |
|---|---|---|
| D-1 | Escalation reasons staff see in the records | Six fixed reasons: not covered by the rules, availability or booking, uncertain, wrong price, invalid reply, service unavailable |
| D-2 | Who writes the "generated automatically" note in the guest's language (BR-027) | The language model writes one sentence in the guest's language (`automaticReplyNotice`); the inquiry processing adds it and the fixed signature "Hotel Tilia" below the reply, and the validator checks that it is present |
| D-3 | Which checks the validator makes without AI (BR-021 names prices only) | Four checks: room type exists, price matches BR-020 for every night, **every EUR amount written in the reply is a quoted price** (closes the gap of a price that the model wrote but did not list), notice present |
| D-4 | What the language model receives | The email's subject and body (not the sender address), today's date, all rules without their metadata, and the pricing settings – never the system section |
| D-5 | Contract format: the contract design profile covers HTTP and events only | JSON Schema 2020-12 with the profile's other conventions (lowerCamelCase fields, RFC 3339 dates); add this to the profile as rule for non-HTTP interfaces |
| D-6 | Reply email format | Plain text UTF-8; subject "Re: " + original subject; In-Reply-To/References set, so the reply appears in the guest's thread; test reply sent unchanged to the monitoring sender |
| D-7 | Where the 3 failed attempts of BR-026 are counted | In the email processing record (status "pending", `attempts` 0–3); a record is created at the first attempt and is the single record of the email (BR-017) |

## Impact analysis

```yaml
change:
  mode: "DESIGN_CONTRACT"
  requirement: "R-AnswerStandardInquiriesAutomatically"
  specification_baseline: "0.2.0 + c8fc6f0"
  reason: "Interface contract of the inquiry processing"
affected:
  goals: [unchanged]
  actors_roles: [unchanged]
  business_processes: ["BP-ProcessCustomerHotelInquiries (unchanged)"]
  business_services: ["BS-HotelInquiryAnsweringService (unchanged)"]
  application_services: ["AS-InquiryProcessingService (unchanged)"]
  application_components: ["AC-InquiryProcessingApplication", "AC-SmallLanguageModel", "AC-ValidatorForGeneratedReply", "AC-MailboxClient", "AC-ConfigurationEditorAndReader (unchanged; file format documented)"]
  interfaces_contracts: ["IFC-InquiryProcessing 0.1.0 (new, proposed)", "API-RuleManagement 0.1.1 (unchanged, schemas reused)", "contract design profile (D-5: addition)"]
  data_objects: ["DO-InquiryResponseRules (format documented)", "DO-EmailProcessingRecords", "DO-Emails"]
  technology_elements: [unchanged]
  work_packages_deliverables: ["WP-DeployAutomatedInquiryHandling (unchanged)"]
  decisions: ["ADR-003", "ADR-004", "ADR-005 (all unchanged)"]
  scenarios: ["SC-007-01 … SC-011-02 (unchanged)"]
  tests: [] # stage 7
open_questions: ["D-1", "D-2", "D-3", "D-4", "D-5", "D-6", "D-7"]
```

## Navrhovaný výstup

- `spec/contracts/proposed/inquiry-processing-0.1.0.yaml` – JSON Schema 2020-12 with: RuleSetFile, LanguageModelRequest,
  LanguageModelResult (AnswerResult | EscalationResult), QuotedPrice, EscalationReason, ValidationRequest,
  ValidationResult, ReplyEmail, EmailProcessingRecord
- `spec/contracts/proposed/contract-mapping-ifc-0.1.0.yaml` – each interface mapped to interaction, providing and using
  component, requirements, rules, data objects, scenarios and decisions

## Validation results

| Check | Result |
|---|---|
| Contract is a valid JSON Schema 2020-12 (meta-schema) | PASS |
| RuleSetFile matches the real rule set file written by slice 1 (from the shipped initial data) | PASS – slice 1 needs no change |
| 12 sample instances: valid results, requests, records, reply email accepted; missing notice, 3-decimal price, unknown reason, system section in the request, subject without "Re:", 4 attempts rejected | PASS |
| All 15 scenarios SC-007-01 … SC-011-02 covered by at least one interface | PASS |
| All 5 requirements and all business rules BR-016 … BR-027 of the slice covered | PASS |
| References to API-RuleManagement 0.1.1 resolve (absolute identifier) | PASS |

## Human contract approval gate (AI rules ch. 9)

| Condition | Status |
|---|---|
| Every interface has a business reason and Requirement ID | met (mapping) |
| Every interface maps to an application service and a providing component | met |
| Names use the glossary | met (inquiry email, automatic reply, escalation, quoted price, monitoring sender, email processing record) |
| Positive and negative scenarios have an observable result | met (15 scenarios) |
| Rules, invariants and lifecycle transitions are enforceable or verifiable | met (validator checks; record states; BR-017 by message id) |
| Authentication, authorization, audit and sensitive data are explicit | met – no user access; sender address not passed to the AI (D-4); records hold personal data (DO marked sensitive); credentials in `.env` (QR-005) |
| Error behaviour and retry/idempotency rules are clear | met if D-7 is accepted (pending/attempts; final states never handled again) |
| Project policy is followed | **open – D-5** (profile has no rule for non-HTTP contracts) |
| Breaking changes have a compatibility decision | not applicable (first version; API-RuleManagement unchanged) |
| All DECISION REQUIRED questions are closed | **open – D-1 … D-7** |

## Traceability summary

Requirement → BP-ProcessCustomerHotelInquiries → BS-HotelInquiryAnsweringService → AS-InquiryProcessingService →
component → interface → scenario, per interface in `contract-mapping-ifc-0.1.0.yaml`. Code and tests follow in stage 7.

## Decision required / ADR

D-1 … D-7 above. No new ADR is needed: the interface styles follow ADR-002, ADR-004 and ADR-005.
