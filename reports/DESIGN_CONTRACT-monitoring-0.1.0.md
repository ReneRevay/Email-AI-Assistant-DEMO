# DESIGN_CONTRACT – monitoring: API-InquiryProcessingStatus 0.1.0 and IFC-Monitoring 0.1.0 (2026-11-23)

## Pochopenie úlohy

Design the contracts of the monitoring slice: the status interface of the email assistant (HTTP, so OpenAPI by the
contract design profile) and the non-HTTP interfaces of the monitoring (JSON Schema): monitoring configuration, test
email, judging of a test reply, alert email. Both contracts are **proposed**; only a human can approve them.

## Režim a specification baseline

Mode: DESIGN_CONTRACT · Change: R-CheckHostAvailabilityPeriodically and the other monitoring requirements ·
Specification: baseline 0.3.0 + approved monitoring spec (commit e323557) · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- `spec/requirements/*.yaml` (5 monitoring requirements, BR-025, BR-028…BR-035, QR-007, QR-008), `spec/application/*.yaml`
  (INT-009…INT-013, AI-InquiryProcessingStatus, DO-MonitoringConfiguration, DO-MonitoringState), stories US-012…US-014
- ADR-002, ADR-003, ADR-004 (amendment 1), ADR-007 (Accepted); contract design profile (http → OpenAPI 3.1, non_http → JSON Schema)
- Views B-01: application-cooperation (EA 33) – flows "connectivity check request" / "monitoring status";
  information-structure (EA 34) – parts of the Monitoring Configuration

## Chýbajúce informácie alebo rozpory

**Resolved by Rene Revay, 2026-11-23:** D-3 changed to a 10-second status timeout; D-1, D-2, D-4 … D-7 as recommended.
Both contracts approved (record: `spec/contracts/approved/approval-monitoring-0.1.0.yaml`). The table shows the state before the decisions.

The specification does not settle the following; the contracts contain the recommended option.

| ID | Open point | AI recommendation in the contract |
|---|---|---|
| D-1 | Where the status interface lives and who may call it | `GET /status` on port 8080 of the email assistant container, reachable only inside the Docker network (not published to the host), without credentials |
| D-2 | A freshly started email assistant has no successful mailbox check yet | The answer says `lastSuccessfulCheckAt: null`; the monitoring then measures the 60 s from `startedAt`, so a restart does not cause a false alarm |
| D-3 | How long the monitoring waits for the status answer | 5 seconds, configurable; no answer in time = failed status check |
| D-4 | Identifying the test email | The monitoring creates the Message-ID itself and remembers it with the send time; body text from `config/monitoring.json`, subject fixed (BR-025) |
| D-5 | Judging a test reply exactly | Matching by In-Reply-To = Message-ID; passed if within 45 s and the body contains the expected reply (spaces and line breaks collapsed); results `passed`, `noReply`, `wrongText` |
| D-6 | Alert texts | Four Slovak texts (failure/recovery × availability/response) in `config/monitoring.json` with the placeholders `{since}`, `{until}`, `{lastError}`; times in hotel local time (Europe/Bratislava) |
| D-7 | Which secrets the monitoring container gets | Only its own: monitoring sender and its password, the email assistant's address, the alert recipient – **not** the Gmail app password or the Claude token (least privilege). New `.env` values: `TILIA_MONITORING_PASSWORD`, `TILIA_ALERT_RECIPIENT` |

Noted, not blocking: with a test email every 60 s, the Gmail inbox receives about 60 test emails per hour (each is
marked as read after the reply) and the monitoring mailbox 60 replies. Fine for the demonstration; for longer runs the
interval can be raised in `config/monitoring.json`.

## Impact analysis

```yaml
change:
  mode: "DESIGN_CONTRACT"
  requirement: "R-CheckHostAvailabilityPeriodically"
  specification_baseline: "0.3.0 + e323557"
  reason: "Contracts of the monitoring slice"
affected:
  goals: [unchanged]
  actors_roles: [unchanged]
  business_processes: ["BP-MonitorEmailServiceAvaibilityAndResponseCapability (unchanged)"]
  business_services: ["BS-ServiceMonitoringAndAlertingService (unchanged)"]
  application_services: ["AS-CoreSystemMonitoringService (unchanged)"]
  application_components: ["AC-InquiryServiceMonitoringApplication", "AC-NetworkClient", "AC-MailBoxClientVersionForMonitoring", "AC-InquiryProcessingApplication (gains the status interface)"]
  interfaces_contracts: ["API-InquiryProcessingStatus 0.1.0 (new, proposed)", "IFC-Monitoring 0.1.0 (new, proposed)", "IFC-InquiryProcessing 0.1.1 (unchanged)"]
  data_objects: ["DO-MonitoringConfiguration", "DO-MonitoringState", "DO-InquiryResponseRules (read-only)"]
  technology_elements: ["NODE-InquiryProcessingMonitoringContainer", "ART-MonitoringConfigurationFileJSON"]
  work_packages_deliverables: ["WP-DeployInquiryMonitoringAndAlerting (unchanged)"]
  decisions: ["ADR-003", "ADR-004", "ADR-007 (all unchanged)"]
  scenarios: ["SC-012-01 … SC-014-03 (unchanged)"]
  tests: [] # stage 7
open_questions: ["D-1", "D-2", "D-3", "D-4", "D-5", "D-6", "D-7"]
```

## Navrhovaný výstup

- `spec/contracts/proposed/inquiry-processing-status-api-0.1.0.yaml` – OpenAPI 3.1: `getStatus` with the Status schema
- `spec/contracts/proposed/monitoring-0.1.0.yaml` – JSON Schema 2020-12: MonitoringConfiguration, MonitoringParameters,
  AlertText, TestEmail, TestReplyCheck, AlertEmail
- `spec/contracts/proposed/contract-mapping-monitoring-0.1.0.yaml` – each interface mapped to interaction, components,
  requirements, rules, data objects, scenarios and decisions

## Validation results

| Check | Result |
|---|---|
| Status API is valid OpenAPI 3.1 | PASS |
| IFC-Monitoring is valid JSON Schema 2020-12 | PASS |
| 8 sample instances: status right after start, demo configuration, test email, alert email accepted; unknown status field, password in the configuration, missing recovery text, other test subject rejected | PASS |
| All 10 scenarios SC-012-01 … SC-014-03 covered | PASS |
| All 5 requirements and BR-028 … BR-035 covered | PASS |

## Human contract approval gate (AI rules ch. 9)

| Condition | Status |
|---|---|
| Every interface has a business reason and Requirement ID | met (mapping) |
| Every interface maps to an application service and a providing component | met |
| Names use the glossary | met (status check, monitoring test email, test reply, failure, failure alert, alert recipient) |
| Positive and negative scenarios have an observable result | met (10 scenarios) |
| Rules, invariants and lifecycle transitions are enforceable or verifiable | met (TestReplyCheck results, failure states) |
| Authentication, authorization, audit and sensitive data are explicit | met if D-1 and D-7 are accepted (internal-only status, no credentials in the answer, least-privilege secrets) |
| Error behaviour and retry/idempotency rules are clear | met (BR-029, BR-031, BR-035, D-3) |
| Project policy is followed | met (HTTP → OpenAPI, non-HTTP → JSON Schema) |
| Breaking changes have a compatibility decision | not applicable (new contracts; existing contracts unchanged) |
| All DECISION REQUIRED questions are closed | **open – D-1 … D-7** |

## Traceability summary

Requirement → BP-MonitorEmailServiceAvaibilityAndResponseCapability → BS-ServiceMonitoringAndAlertingService →
AS-CoreSystemMonitoringService → component → interface → scenario, per interface in
`contract-mapping-monitoring-0.1.0.yaml`. Code and tests follow in stage 7.

## Decision required / ADR

D-1 … D-7 above. No new ADR is needed: the status interface follows ADR-007, the mailbox ADR-004.
