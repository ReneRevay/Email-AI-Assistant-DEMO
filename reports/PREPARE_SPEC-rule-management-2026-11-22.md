# Rule management – PREPARE_SPEC drafts

Everything in this folder is a **draft**. The folder mirrors `spec/`; after review, the team moves each file into
the matching authoritative file and sets the approval there. Nothing here is approved by the AI.

## Pochopenie úlohy

Prepare the stage 1–5 specification for the first slice, rule management (WP-EstablishHotelRuleManagement):
staff read the rule set, the manager maintains it (create, read, update, delete), every change is traceable,
and the rule set is the single source of truth for the email assistant.

## Režim a specification baseline

Mode: PREPARE_SPEC · Change: R-MaintainBasePricesAndPricingRules (+ related WP1 requirements) ·
Specification baseline: 0.1.0 · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- Views (approved, B-01): solution-concept, layered, motivation-hotel-information-source-of-truth (EA 22),
  strategy views EA 23–25, requirements-realization (EA 37), business-process-cooperation-to-be (EA 31), product (EA 38),
  application-usage (EA 39), service-realization (EA 40), application-structure (EA 32), application-cooperation (EA 33),
  information-structure (EA 34), technology (EA 42), technology-usage (EA 41), implementation-migration (EA 46)
- `spec/architecture/migration/implementation-context.yaml`, `spec/drafts/model-element-inventory.yaml` (IDs)
- Team decisions in the working session of 2026-11-22 (Rene Revay): rule categories, CRUD, roles, change history,
  validation rules, optimistic concurrency, event pricing (global window and global cap, also during the event),
  price-requirement interpretation (A), system section in the rule set, Python/FastAPI/Jinja2/Docker Compose.

## Chýbajúce informácie alebo rozpory

All questions are answered by the team (Rene Revay, 2026-11-22) and worked into the drafts:

| ID | Question | Answer | Where |
|---|---|---|---|
| Q-1 | New Data Object DO-RuleChangeHistory (not in the model): owned by Configuration Editor and Reader, own file next to the rule set? Added to EA? | Confirmed; text-only, not added to the EA model | data-objects.yaml, deployment.yaml |
| Q-2 | New requirement R-ProtectSystemSection? | Confirmed | requirements.yaml |
| Q-3 | Source goal of R-MaintainBasePricesAndPricingRules and R-RecordInformationChangeHistory (only via the principle in the model): G-EstablishACentralizedAndMaintainedSourceOfHotelInformation? | Confirmed | requirements.yaml |
| Q-4 | Event pricing window: whole days 0–365; new rule set starts with 0 days and 0 %? | Confirmed → BR-013, BR-014, SC-006-03, SC-006-04 | business-rules.yaml, US-006 |
| Q-5 | Session ends at logout or browser close, no timeout? | Confirmed | ADR-001 |

Noted, not blocking:

- The receptionist has no business role for reading rules in the model; the drafts use the actor directly (Product view shows the access).
- "Hotel Pricing Changed" is modelled as a business process in EA 31 but acts as the trigger; the drafts use it as the trigger.

## Impact analysis

```yaml
change:
  mode: "PREPARE_SPEC"
  requirement: "R-MaintainBasePricesAndPricingRules"
  specification_baseline: "0.1.0"
  reason: "First slice: rule management (WP-EstablishHotelRuleManagement)"
affected:
  goals: ["G-EstablishACentralizedAndMaintainedSourceOfHotelInformation", "G-EnableHotelStaffToUpdateReferenceInformationEasily", "G-ImproveAccuracyAndConsistencyOfAIGeneratedResponsesAndOffers"]
  actors_roles: ["ACT-Manager", "ROLE-ResponseRuleAdministrator", "ACT-Receptionist"]
  business_processes: ["BP-MaintainHotelReferenceInformation"]
  business_services: ["BS-RuleManagementService"]
  application_services: ["AS-InquiryProcessingRuleConfigurationService"]
  application_components: ["AC-InquiryHandlingRulesConfigurationApplication", "AC-WebApplicationFrontend", "AC-WebApplicationBackend", "AC-UpdatedRulesValidator", "AC-ConfigurationEditorAndReader"]
  interfaces_contracts: ["AI-WebGUI", "AI-BackendAPI"]
  data_objects: ["DO-InquiryResponseRules", "DO-RuleChangeHistory (new)"]
  technology_elements: ["NODE-MainServicesServer", "NODE-RuleConfigurationContainer", "SSW-DockerEngine", "TS-RuleConfigurationHostingService", "ART-InquiryResponseRulesFileJSON", "ART-RuleConfigurationImage (new)", "ART-RuleChangeHistoryFile (new)"]
  work_packages_deliverables: ["WP-EstablishHotelRuleManagement", "D-HotelRuleManagementApplication", "D-CentralizedHotelReferenceData"]
  decisions: ["ADR-001", "ADR-002", "ADR-003"]
  scenarios: ["SC-001-01..03", "SC-002-01..03", "SC-003-01..04", "SC-004-01..02", "SC-005-01", "SC-006-01..04"]
  tests: [] # stage 7
open_questions: []
```

## Navrhovaný výstup

| Draft | Moves to |
|---|---|
| `glossary.md` | `spec/glossary.md` |
| `requirements/requirements.yaml`, `business-rules.yaml`, `quality-requirements.yaml` | `spec/requirements/` |
| `business/actors-processes.yaml`, `business/scenarios/BSC-001-maintain-rules.md` | `spec/business/` |
| `application/components.yaml`, `service-realization.yaml`, `interactions.yaml`, `data-objects.yaml`, `lifecycles.yaml` | `spec/application/` |
| `stories/US-001..US-006.md`, `stories/features/*.feature` | `spec/stories/` |
| `technology/technology-context.yaml`, `deployment.yaml` | `spec/technology/` |
| `architecture/decisions/ADR-001..003` | `spec/architecture/decisions/` (status set by the team) |
| `traceability/traceability.yaml` | `spec/traceability/traceability.yaml` |

## Validation results

- All 66 element IDs used exist in `model-element-inventory.yaml` or are marked `in_model: false` (4 new elements): PASS
- All 17 scenarios are referenced by a requirement or rule, and every referenced scenario exists: PASS
- All referenced business rules BR-001..BR-014 are defined: PASS
- Every scenario has an observable result; important rules have a positive and a negative scenario: PASS
- YAML syntax: UNKNOWN (no YAML parser installed; files follow the template's format)

## Traceability summary

Driver → Goal → Requirement → Process → Business Service → Application Service → Component → Data Object →
Scenario is drafted in `traceability/traceability.yaml`. Contract and test links follow in stages 6–7.

## Decision required / ADR

- No open question.
- ADR-001 (login), ADR-002 (technology stack), ADR-003 (system section) are **Proposed**; the team sets them to
  Accepted. ADR-003 deviates from the model (Expected Test Response moves from Monitoring Configuration to the rule set).
