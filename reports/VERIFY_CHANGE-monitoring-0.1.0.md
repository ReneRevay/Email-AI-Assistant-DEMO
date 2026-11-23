# VERIFY_CHANGE – monitoring, API-InquiryProcessingStatus 0.1.0 and IFC-Monitoring 0.1.0 (2026-11-23)

## Pochopenie úlohy

Verify the monitoring slice (WP-DeployInquiryMonitoringAndAlerting) end to end: specification, approved contracts,
code, tests, the three running containers and a real failure and recovery of the email assistant. This report changes
no specification, contract, code, test or decision.

## Režim a specification baseline

Mode: VERIFY_CHANGE · Change: R-CheckHostAvailabilityPeriodically and the other monitoring requirements ·
Specification: baseline 0.3.0 + monitoring (e323557) · Architecture baseline: B-01 ·
Approved contracts: API-InquiryProcessingStatus 0.1.0, IFC-Monitoring 0.1.0 · Code: commit b63cf7c · AI rules 4.0

## Použité autoritatívne vstupy

`spec/manifest.yaml` and the files it registers; `spec/contracts/approved/*`; ADR-001…ADR-007 (Accepted);
`src/monitoring/`, `src/inquiry_processing/status.py`, `tests/`, `Dockerfile.monitoring`, `docker-compose.yml`,
`config/monitoring.json`; the running containers `rule-config`, `inquiry-processing`, `monitoring`.

## Validation results

| # | Check (AI rules ch. 11) | Result | Evidence |
|---|---|---|---|
| 1 | Syntax and schema of files | PASS | 33 YAML files parse; 3 OpenAPI 3.1 contracts and 3 JSON Schema 2020-12 contracts valid. |
| 2 | Every used ID exists | PASS | 218 IDs in spec, code and deployment files resolve to the model inventory or to elements marked `in_model: false`. |
| 3 | Traceability from requirement to test | PASS | The 5 monitoring requirements have 1–5 acceptance scenarios each, all run by `tests/acceptance/test_monitoring.py`; `traceability.yaml` links components → modules → tests. In total 15 approved requirements and 43 scenarios. |
| 4 | Service Realization and Application Usage | PASS | BS-ServiceMonitoringAndAlertingService ← BP-MonitorEmailServiceAvaibilityAndResponseCapability ← AS-CoreSystemMonitoringService ← AC-InquiryServiceMonitoringApplication (EA 39/40); the contract mapping names the same service for all interfaces. |
| 5 | Component boundaries and dependencies | PASS | `tests/test_architecture.py` (19 tests): monitoring application uses only network client, mailbox client and contract; the three applications import nothing from each other – monitoring reaches the email assistant only through the status interface (INT-010) and the rule set only through the file (INT-013). |
| 6 | Code matches the approved contracts | PASS | Status answers of the real status server and of the running container validate against API-InquiryProcessingStatus 0.1.0; configuration, test emails, reply checks and alerts are checked against IFC-Monitoring 0.1.0 at runtime and in tests. centrum.sk supports no IMAP HEADER search, so replies are found with `UNSEEN SINCE` and matched by In-Reply-To in the client – the contract's matching rule (D-5) is unchanged. |
| 7 | Scenarios and invariants covered | PASS | 10/10 monitoring scenarios pass (simulated clock); unit tests cover the 60 s rule after a restart (D-2), collapsed whitespace (D-5), late replies (BR-031) and alert placeholders (BR-034). |
| 8 | Deployable artifact matches the deployment context | PASS | Image `tilia/monitoring:0.1.0` (ART-MonitoringImage) runs as user `tilia`; its environment holds only TILIA_MONITORING_SENDER/PASSWORD, TILIA_ASSISTANT_ADDRESS, TILIA_ALERT_RECIPIENT and non-secret paths – no Gmail password, no Claude token (D-7, QR-008); rule set and configuration mounted read-only; status port 8080 exposed only inside the Docker network – not reachable from the host (D-1, ADR-007). |
| 9 | ADR status and open questions | PASS | ADR-001…ADR-007 Accepted; contract decisions D-1…D-7 resolved (approval-monitoring-0.1.0.yaml); no open question. |
| 10 | Real services | PASS | Live tests: login to the monitoring mailbox at centrum.sk (SMTP and IMAP with the supported search) and to Gmail. |
| 11 | Real failure and recovery | PASS | 2026-11-23, UTC: 03:44:45 email assistant stopped → 03:45:00 and 03:45:30 failed status checks → 03:45:31 **one** availability alert → 03:45:46 test without reply → 03:45:47 **one** response alert → further failures without alerts → 03:46:42 restarted → 03:47:03 availability recovered message → 03:47:18 test passed after 13 s → 03:47:19 response recovered message. Since the start: 8 test emails, 6 passed, 2 failed (both during the outage), 4 alerts sent, 0 alerts lost. |

Test run: 141 passed (43 acceptance, 13 + contract checks, 19 architecture, unit tests); live tests on request.

## Findings and limitations

| ID | Finding | Status |
|---|---|---|
| F-9 | All containers run on one Docker host, so the status check cannot detect a failure of the whole host; the model's separate Monitoring Node could. | Accepted deviation (ADR-002, technology context) |
| F-10 | centrum.sk's IMAP server has no HEADER search; the monitoring fetches the In-Reply-To header of unread emails since the test's day and compares it itself. Late replies to earlier test emails are marked as read along the way. | Information – contract unchanged |
| F-11 | With a test email every 60 s, about 60 test emails per hour reach the Gmail inbox (marked as read after the reply). | Information – `docker compose stop monitoring` outside demonstrations, or a longer interval in `config/monitoring.json` |
| F-12 | The monitoring state is in memory; after a restart of the monitoring, a failure that is still going on is reported once more. | Accepted (Q-4) |
| F-13 | The status interface has no credentials. | Accepted (D-1): reachable only inside the Docker network |

## Impact analysis

```yaml
change:
  mode: "VERIFY_CHANGE"
  requirement: "R-CheckHostAvailabilityPeriodically"
  specification_baseline: "0.3.0 + e323557"
  reason: "Verification of the monitoring slice before the final baseline"
affected: {} # verification changes nothing
open_questions: []
```

## Traceability summary

Goal → requirement → process → business service → application service → component → contract interface → module →
acceptance, contract, unit and live tests is complete for the slice (`traceability.yaml`,
`contract-mapping-monitoring-0.1.0.yaml`). With this slice all three Work Packages of the implementation context
are realized.

## Decision required / ADR

None. Marking a new specification baseline after this verification is a human decision.
