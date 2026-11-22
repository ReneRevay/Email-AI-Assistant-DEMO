# DESIGN_CONTRACT – API-RuleManagement 0.1.0 (2026-11-22)

## Pochopenie úlohy

Design the contract of the Backend API (AI-BackendAPI) of the rule configuration application for the approved
rule management slice. The contract is **proposed**; only a human can approve it and move it to `spec/contracts/approved/`.

## Režim a specification baseline

Mode: DESIGN_CONTRACT · Change: R-MaintainBasePricesAndPricingRules and related WP1 requirements ·
Specification baseline: 0.1.0 (commit 5720527) · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- `spec/requirements/*.yaml`, `spec/business/actors-processes.yaml`, `spec/application/*.yaml`,
  `spec/stories/**` (all approved 2026-11-22)
- ADR-001, ADR-002, ADR-003 (Accepted), `spec/policies/contract-design-profile.yaml` (approved)
- Views B-01: application-structure (EA 32), application-cooperation (EA 33) – AI-BackendAPI composed in
  AC-WebApplicationBackend, used by AC-WebApplicationFrontend ("API requests" / "API response")

Interface type: HTTP API, synchronous (INT-001, ADR-002) – decided by the specification; no event interface.

Profile rules applied: OpenAPI 3.1; kebab-case plural paths; lowerCamelCase operationIds; RFC 3339 UTC; Problem
Details (RFC 9457); session cookie (ADR-001); authorization per operation; breaking changes need a human decision.

## Chýbajúce informácie alebo rozpory

**Resolved by Rene Revay, 2026-11-22:** D-1 no (→ BR-015, SC-003-05) · D-2 as proposed (→ BR-001) ·
D-3 accepted (→ contract description) · D-4 yes (→ BR-010). Contract 0.1.0 approved and moved to
`spec/contracts/approved/` (record: `approval-0.1.0.yaml`). The tables below show the state before approval.

The specification does not settle the following. The contract contains the recommended option, marked; it must not
be approved before each is answered (approval gate, AI rules ch. 9).

| ID | Open point | Options | AI recommendation | Where to record |
|---|---|---|---|---|
| D-1 | Can a rule's category change when it is updated (e.g. a service becomes hotel information)? | A: no – delete and create a new rule · B: yes | A (keeps history per rule meaningful) | Business rule |
| D-2 | Which fields are required (BR-001 says "required fields" but does not list them)? | Contract proposal: all fields required except event description, service description and service hours/season | as proposed | Data objects / business rule |
| D-3 | Retrying a failed create can create the rule twice (POST is not idempotent). | A: accept for the mock-up – the manager sees the duplicate and deletes it · B: add an idempotency key | A | Contract / quality requirement |
| D-4 | Are changes of the pricing settings recorded in the change history? The glossary calls a pricing setting a rule, so the contract records them (ruleId "pricing-settings"). | A: yes · B: no | A | Business rule BR-010 |

## Impact analysis

```yaml
change:
  mode: "DESIGN_CONTRACT"
  requirement: "R-MaintainBasePricesAndPricingRules"
  specification_baseline: "0.1.0"
  reason: "Contract of AI-BackendAPI for the rule management slice"
affected:
  goals: [unchanged]
  actors_roles: ["ACT-Manager (unchanged)", "ACT-Receptionist (unchanged)", "ROLE-ResponseRuleAdministrator (unchanged)"]
  business_processes: ["BP-MaintainHotelReferenceInformation (unchanged)"]
  business_services: ["BS-RuleManagementService (unchanged)"]
  application_services: ["AS-InquiryProcessingRuleConfigurationService (unchanged)"]
  application_components: ["AC-WebApplicationBackend (unchanged)", "AC-WebApplicationFrontend (unchanged, consumer)"]
  interfaces_contracts: ["AI-BackendAPI → API-RuleManagement 0.1.0 (new, proposed)"]
  data_objects: ["DO-InquiryResponseRules (unchanged)", "DO-RuleChangeHistory (unchanged)"]
  technology_elements: [unchanged]
  work_packages_deliverables: ["WP-EstablishHotelRuleManagement (unchanged)", "D-HotelRuleManagementApplication (unchanged)"]
  decisions: ["ADR-001", "ADR-002", "ADR-003 (all unchanged)"]
  scenarios: ["SC-001-01 … SC-006-04 (unchanged)"]
  tests: [] # stage 7
open_questions: ["D-1", "D-2", "D-3", "D-4"]
```

## Navrhovaný výstup

- `spec/contracts/proposed/rule-management-api-0.1.0.yaml` – OpenAPI 3.1, 11 operations:
  sessions (createSession, getCurrentSession, deleteCurrentSession), rules (listRules, getRule, createRule,
  updateRule, deleteRule), pricing settings (getPricingSettings, updatePricingSettings), change history
  (listChangeHistoryEntries)
- `spec/contracts/proposed/contract-mapping-0.1.0.yaml` – every operation mapped to requirements, application
  service, component, business rules, data objects and scenarios

## Validation results

| Check | Result |
|---|---|
| OpenAPI 3.1 syntax and schema (openapi-spec-validator) | PASS |
| All YAML files in `spec/` parse | PASS |
| Every operation has a mapping, every mapping an operation | PASS |
| Every scenario SC-001-01 … SC-006-04 is covered by at least one operation | PASS |
| Every requirement of the slice is covered | PASS – R-AIAdjustedPricesMustNeverSupersetStaffBasePrices is not applicable (realized in slice 2) |
| Every business rule is covered | PASS – BR-012 not applicable (applied in slice 2) |
| System section not reachable through any operation (BR-007) | PASS – no path; addressing it returns 404 |

## Human contract approval gate (AI rules ch. 9)

| Condition | Status |
|---|---|
| Every operation has a business reason and Requirement ID | met (mapping) |
| Every operation maps to an Application Service and a providing Component | met (AS-InquiryProcessingRuleConfigurationService, AC-WebApplicationBackend) |
| Names use the glossary | met (rule, rule category, pricing settings, change history entry, version) |
| Positive and negative scenarios have an observable result | met (17 scenarios) |
| Rules, invariants and lifecycle transitions are enforceable or verifiable | met (422 for BR-001..006/013, 409 for BR-009, history for BR-010) |
| Authentication, authorization, audit and sensitive data are explicit | met (session cookie, roles per operation, change history; passwords never returned) |
| Error behaviour and retry/idempotency rules are clear | **open – D-3** |
| Project policy is followed | met (contract design profile) |
| Breaking changes have a compatibility decision | not applicable (first version) |
| All DECISION REQUIRED questions are closed | **open – D-1 … D-4** |

## Traceability summary

Requirement → BP-MaintainHotelReferenceInformation → BS-RuleManagementService →
AS-InquiryProcessingRuleConfigurationService → AC-WebApplicationBackend (AI-BackendAPI) → operation → scenario;
recorded per operation in `contract-mapping-0.1.0.yaml`. Code and test links follow in stage 7.

## Decision required / ADR

D-1 … D-4 above. No new ADR is needed: the interface style is covered by ADR-002, authentication by ADR-001.
