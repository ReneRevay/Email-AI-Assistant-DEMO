# Inquiry answering – PREPARE_SPEC drafts

Everything in this folder is a **draft**. It mirrors `spec/` but contains only the **additions** of this slice;
after review, each file is appended to the matching authoritative file. Nothing here is approved by the AI.

## Pochopenie úlohy

Prepare the stage 1–5 specification for the second slice, inquiry answering (WP-DeployAutomatedInquiryHandling):
unread inquiry emails from the configured sender are answered automatically from the rule set, or escalated to
hotel staff; the monitoring test email gets its fixed reply.

## Režim a specification baseline

Mode: PREPARE_SPEC · Change: R-AnswerStandardInquiriesAutomatically (+ R-UseVerifiedHotelInformation,
R-EscalateRequestsRequiringHumanReview, R-AIAdjustedPricesMustNeverSupersetStaffBasePrices, R-AnswerMonitoringTestEmail) ·
Specification baseline: 0.2.0 · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- Approved views B-01: motivation-automatic-email-support (EA 5), strategy-email-generation (EA 19),
  strategy-non-standard-email-handling (EA 20), value-stream (EA 36), business-process-cooperation-to-be (EA 31) and
  -as-is (EA 48), application-usage (EA 39), service-realization (EA 40), application-structure (EA 32),
  application-cooperation (EA 33), information-structure (EA 34), technology (EA 42), technology-usage (EA 41), layered (EA 43)
- Baseline 0.2.0: rule set (DO-InquiryResponseRules, BR-012, BR-014), ADR-002, ADR-003, INT-004, finding F-2
- Enterprise Continuum report (EC-A09 → EC-S07: unanswerable email stays unread for staff; validator checks hard limits)
- Team decisions of 2026-11-23 (Rene Revay): escalation with label, structured AI result plus fixed price check,
  full event increase (B), availability never in the rules and always to staff, reply in the guest's language,
  test email without AI, unread inbox emails of one configured sender, 60 s checks, Claude token in `.env`,
  personal Gmail, no records page, same container user as rule configuration

## Chýbajúce informácie alebo rozpory

**Answers of Rene Revay, 2026-11-23 (worked into the drafts):** Q-1 C (→ BR-020, SC-008-04, SC-008-05) ·
Q-2 A, whole cents (→ BR-020, 106.80 EUR) · Q-3 A (→ BR-026, SC-010-03, SC-010-04) · Q-4 revised: a separate monitoring
Gmail address sends the test email; it is recognized by subject **and** monitoring sender (→ BR-016, BR-025, SC-011-02) · Q-5 yes, industry standard (→ BR-027) · Q-6 "no availability" is part of the rule set
definition, not a constraint (→ data-objects.yaml, glossary; C-NoAvailabilityInRules removed). Still open: Q-6 for
R-AnswerStandardInquiriesAutomatically and R-AnswerMonitoringTestEmail (see chat). Consequence for slice 3: the
monitoring uses its own Gmail account (monitoring sender) to send the test email and read the reply.

The questions as asked:

| ID | Question | Options | AI recommendation | Where |
|---|---|---|---|---|
| Q-1 | Which date decides whether the event increase applies (BR-012 says "from start minus window until end", but not of which date)? | A: the day the email is answered (your festival example: asked on 20 April) · B: the night the guest asks about · C: both – the night is within the event dates **and** the email is answered within the window | C (a July stay asked about in April gets no festival price; a festival night asked about 3 months early neither) | BR-020 |
| Q-2 | Rounding of the increased price (89 EUR + 20 % = 106.80 EUR) | A: to cents (106.80) · B: to whole EUR, rounded half up (107) | B (cleaner prices for guests) | BR-020 |
| Q-3 | AI service or mailbox unavailable, or the AI answer cannot be read | A: email stays unread, tried again at the next check; after 3 failed attempts escalated with the reason · B: escalate at once · C: retry forever | A | BR-026, SC-010-03 |
| Q-4 | From which senders is the monitoring test email accepted? Monitoring (slice 3) sends it to the same mailbox, possibly from the mailbox's own address. | A: configured sender or the mailbox's own address · B: configured sender only | A | BR-025, BR-016 |
| Q-5 | Should an automatic reply say that it was generated automatically, with a signature? | A: yes – short note and signature "Hotel Tilia" · B: no note | A (honest towards guests) | Business rule (new) |
| Q-6 | New elements not in the model: requirements R-AnswerStandardInquiriesAutomatically and R-AnswerMonitoringTestEmail, constraint C-NoAvailabilityInRules (from your answer 4). Confirm them. | | confirm | requirements.yaml |

Noted, not blocking:

- The model has no requirement that standard inquiries are answered automatically – only the outcome
  "Standard customer inquiries receive AI-generated responses"; Q-6 adds it.
- SC-008-01/02 use dates on which options A, B and C of Q-1 agree; more scenarios follow after Q-1.
- The interface contract (stage 6) will cover: the structured result of the Small Language Model, the check request
  and result of the Validator for Generated reply, the reply email format, and the email processing record.

## Impact analysis

```yaml
change:
  mode: "PREPARE_SPEC"
  requirement: "R-AnswerStandardInquiriesAutomatically"
  specification_baseline: "0.2.0"
  reason: "Second slice: inquiry answering (WP-DeployAutomatedInquiryHandling)"
affected:
  goals: ["G-ReduceManualEmailHandlingWorkload (new in spec)", "G-ImproveAccuracyAndConsistencyOfAIGeneratedResponsesAndOffers"]
  actors_roles: ["SH-Customer", "ROLE-HotelInquiryHandler", "ACT-Manager", "ACT-Receptionist"]
  business_processes: ["BP-ProcessCustomerHotelInquiries", "BP-FetchUnreadEmails", "BP-GenerateAndSendAutomatedResponse", "BP-HandleInquiryAndSendResponseManually"]
  business_services: ["BS-HotelInquiryAnsweringService"]
  application_services: ["AS-InquiryProcessingService"]
  application_components: ["AC-InquiryProcessingApplication", "AC-MailboxClient", "AC-SmallLanguageModel", "AC-ValidatorForGeneratedReply", "AC-HorecClient (not realized)"]
  interfaces_contracts: ["AI-TiliaMailInterface (Gmail)", "interface contract of the inquiry processing (stage 6)"]
  data_objects: ["DO-Emails", "DO-EmailProcessingRecords", "DO-InquiryResponseRules (read-only)"]
  technology_elements: ["NODE-InquiryProcessingContainer", "TS-InquiryProcessingRuntimeService", "ART-ProcessedEmailsSQLite", "ART-InquiryProcessingImage (new)", "NODE-SLMContainer (not used)"]
  work_packages_deliverables: ["WP-DeployAutomatedInquiryHandling", "D-IntegratedAIEmailResponseSystem", "D-HumanReviewAndHandoverWorkflow"]
  decisions: ["ADR-004 (new)", "ADR-005 (new)", "ADR-006 (new)", "ADR-002", "ADR-003"]
  scenarios: ["SC-007-01..03", "SC-008-01..03", "SC-009-01", "SC-010-01..03", "SC-011-01"]
  tests: [] # stage 7
open_questions: ["Q-1", "Q-2", "Q-3", "Q-4", "Q-5", "Q-6"]
```

## Navrhovaný výstup

| Draft | Appended to |
|---|---|
| `glossary.md` | `spec/glossary.md` |
| `requirements/requirements.yaml`, `business-rules.yaml`, `quality-requirements.yaml` | `spec/requirements/` |
| `business/actors-processes.yaml`, `business/scenarios/BSC-002-answer-guest-email.md` | `spec/business/` |
| `application/components.yaml`, `service-realization.yaml`, `interactions.yaml`, `data-objects.yaml`, `lifecycles.yaml` | `spec/application/` |
| `stories/US-007..US-011.md`, `stories/features/US-007..US-011.feature` | `spec/stories/` |
| `technology/technology-context.yaml`, `deployment.yaml` | `spec/technology/` |
| `architecture/decisions/ADR-004..006` | `spec/architecture/decisions/` (status set by the team) |
| `traceability/traceability.yaml` | `spec/traceability/traceability.yaml` |

## Validation results

- All 48 element IDs exist in the model inventory or are marked `in_model: false` (4 new): PASS
- All 11 scenarios are referenced, and every referenced scenario exists: PASS
- All referenced business rules (BR-007, BR-012, BR-016…BR-026) are defined: PASS
- All 12 YAML drafts parse: PASS
- Every scenario has an observable result: PASS, except SC-010-03 (depends on Q-3) – UNKNOWN

## Traceability summary

Driver → Goal → Requirement → Process → Business Service → Application Service → Component → Data Object →
Scenario is drafted in `traceability/traceability.yaml`.

## Decision required / ADR

- Q-1 … Q-6 above.
- ADR-004 (Gmail, one configured sender), ADR-005 (Claude via CLI instead of the on-premises model),
  ADR-006 (no Horec) are **Proposed**; the team sets them to Accepted.
