# VERIFY_CHANGE – rule management, API-RuleManagement 0.1.1 (2026-11-23)

## Pochopenie úlohy

Verify the rule management slice (WP-EstablishHotelRuleManagement) end to end: specification, approved contract,
code, tests and the running container. This report changes no specification, contract, code, test or decision.

## Režim a specification baseline

Mode: VERIFY_CHANGE · Change: R-MaintainBasePricesAndPricingRules and related WP1 requirements ·
Specification baseline: 0.1.0 · Architecture baseline: B-01 · Approved contract: API-RuleManagement 0.1.1 ·
Code: commit 9719668 · AI rules 4.0

## Použité autoritatívne vstupy

`spec/manifest.yaml` and the files it registers; `spec/contracts/approved/*-0.1.1.yaml`; ADR-001…003 (Accepted);
`src/`, `tests/`, `Dockerfile`, `docker-compose.yml`; image `tilia/rule-config:0.1.1` built 2026-11-23.

## Validation results

| # | Check (AI rules ch. 11) | Result | Evidence |
|---|---|---|---|
| 1 | Syntax and schema of files | PASS | 23 YAML files in `spec/` parse; contracts 0.1.0 and 0.1.1 are valid OpenAPI 3.1 (openapi-spec-validator). |
| 2 | Every used ID exists | PASS | 201 IDs in spec, code and deployment files resolve to the model inventory or to elements marked `in_model: false`; the only other match is the placeholder `R-ID` in the prompt templates. |
| 3 | Traceability from requirement to test | PASS | Each of the 5 requirements realized in this slice has 1–10 acceptance scenarios, all run by `tests/acceptance/test_rule_management.py`; `traceability.yaml` links contract → code → tests. R-AIAdjustedPricesMustNeverSupersetStaffBasePrices: **not applicable** – realized in slice 2 (implementation-context.yaml, WP-DeployAutomatedInquiryHandling). |
| 4 | Service Realization and Application Usage | PASS | BS-RuleManagementService ← BP-MaintainHotelReferenceInformation ← AS-InquiryProcessingRuleConfigurationService ← AC-InquiryHandlingRulesConfigurationApplication (service-realization.yaml, views EA 39/40); the contract mapping names the same service and component for all 11 operations. |
| 5 | Component boundaries and dependencies | PASS | `tests/test_architecture.py` (5 tests): frontend imports no other component (uses the Backend API only, INT-001); validator and store import no component; backend uses only validator and store. |
| 6 | Code matches the approved contract | PASS | `tests/test_contract.py`: all 11 operationIds with method and path match 0.1.1 exactly; 38 calls covering every declared status return only declared statuses with bodies valid against the contract schemas. Two deviations were found during implementation and fixed before this report (null optional fields, null businessRule). |
| 7 | Scenarios and invariants covered | PASS | 18/18 scenarios pass. Invariants: BR-007 (system section) – SC-001-03, SC-003-04, unit test; BR-009 (no lost update) – SC-003-02, unit test; BR-010 (every change recorded) – SC-002-01, SC-004-01, SC-005-01, unit tests incl. failed write. BR-005 and BR-006 have no Gherkin scenario; they are covered by unit and contract tests. |
| 8 | Deployable artifact matches the deployment context | PASS | Image `tilia/rule-config:0.1.1` (ART-RuleConfigurationImage) runs as service `rule-config` (NODE-RuleConfigurationContainer) on Docker Engine; rule set and history in volume `rules-data`; users file mounted read-only, not in the image or repository (QR-003); runs as non-root user `tilia`. Fresh-volume run: 12/12 live checks passed (example rules, history per rule, pricing 0/0, 401/403/409/422/404). |
| 9 | ADR status and open questions | PASS | ADR-001, ADR-002, ADR-003 Accepted; `open-questions.md` has no open item for this slice; contract decisions D-1…D-4 resolved (approval-0.1.0.yaml); 0.1.1 approved (approval-0.1.1.yaml). |
| 10 | Web GUI in a browser | PASS (human) | Clicked through all pages and functions by Rene Revay on 2026-11-23; no automated browser test exists. |

Test run: 54 passed (18 acceptance, 13 contract, 5 architecture, 18 unit).

## Findings and accepted limitations

| ID | Finding | Status |
|---|---|---|
| F-1 | Crash window: a save writes the rule set first, then the history entry. A crash exactly between the two leaves a saved change without history entry (BR-010). | **Accepted for the mock-up** by Rene Revay, 2026-11-23. |
| F-2 | The rule set file is created with permissions 600 (owner only, user `tilia`, uid 1000). INT-004 requires the inquiry processing container (slice 2) to read it; that container must run with the same uid, or the file must be made group-readable. | Open – to be decided in slice 2 (affects INT-004, ADR-002). |
| F-3 | Without `TILIA_SESSION_SECRET`, sessions end when the container restarts. Consistent with ADR-001 (no lasting sessions). | Information only. |
| F-4 | The example rules in `config/rules.initial.json` are invented demo data, not the hotel's real information. | Information only (README). |

## Impact analysis

```yaml
change:
  mode: "VERIFY_CHANGE"
  requirement: "R-MaintainBasePricesAndPricingRules"
  specification_baseline: "0.1.0"
  reason: "Verification of the rule management slice before a new baseline"
affected: {} # verification changes nothing
open_questions: ["F-2 (slice 2)"]
```

## Traceability summary

Goal → requirement → process → business service → application service → component → contract operation → code
module → acceptance/contract/unit test is complete for the slice (`traceability.yaml`, `contract-mapping-0.1.1.yaml`).

## Decision required / ADR

None for this slice. F-2 must be decided before the inquiry processing container reads the rule set (slice 2).
Marking a new specification baseline after this verification is a human decision.
