# Monitoring – PREPARE_SPEC drafts

Everything in this folder is a **draft**. It mirrors `spec/` but contains only the **additions** of this slice;
after review, each file is appended to the matching authoritative file. Nothing here is approved by the AI.

## Pochopenie úlohy

Prepare the stage 1–5 specification for the third slice, monitoring (WP-DeployInquiryMonitoringAndAlerting): a
regular status check ("ping") of the email assistant, a regular monitoring test email that must be answered in time,
and failure alerts to hotel staff.

## Režim a specification baseline

Mode: PREPARE_SPEC · Change: R-CheckHostAvailabilityPeriodically, R-CheckEmailServiceAvailability,
R-SendScheduledTestEmails, R-VerifyTestResponsesWithinTheDefinedTimeLimit, R-NotifyStaffOfDetectedFailures ·
Specification baseline: 0.3.0 · Architecture baseline: B-01 · AI rules 4.0

## Použité autoritatívne vstupy

- Approved views B-01: motivation-email-service-monitoring (EA 26), strategy views EA 27–29,
  business-process-cooperation-to-be (EA 31), application-usage (EA 39), service-realization (EA 40),
  application-structure (EA 32), application-cooperation (EA 33), information-structure (EA 34), technology (EA 42),
  technology-usage (EA 41), implementation-migration (EA 46)
- Baseline 0.3.0: ADR-002 (one Docker host), ADR-003 (expected reply in the system section), ADR-004 with
  amendment 1 (monitoring sender at centrum.sk, SMTP/IMAP), BR-025 (test email subject, monitoring sender), QR-004
  (mailbox check every 15 s)
- Enterprise Continuum report (EC-A11 → EC-S08: own mailbox client for monitoring, Network Client checks the other
  container, alerts to the hotel's general mailbox)
- Team decisions of 2026-11-23 (Rene Revay): status interface "ping" (option A), status check every 30 s, test email
  every 60 s, reply limit 45 s, all configurable, reply matched by Message-ID and expected text, test email text and
  alert texts in `config/monitoring.json`, alert recipient in `.env`, one alert per start and end of a failure,
  2 failed status checks before a failure, alert that cannot be sent is logged only

## Chýbajúce informácie alebo rozpory

**Answers of Rene Revay, 2026-11-23:** Q-1 yes (Network Client) · Q-2 60 s · Q-3 yes · Q-4 accepted · Q-5 Slovak –
all as recommended and worked into the drafts.

| ID | Question | AI recommendation | Where |
|---|---|---|---|
| Q-1 | The structure view (EA 32) calls the component "Network Client", the Cooperation view (EA 33) "Network Watchdog". Same component? | Yes – use "Network Client" (structure view) | components.yaml |
| Q-2 | When does the email assistant count as stuck? It checks the mailbox every 15 s. | When its last successful mailbox check is older than 60 s (4 missed checks) | BR-028 |
| Q-3 | Does one failed test email already start a response failure (status checks need 2)? | Yes – tests run only every 60 s and the 45 s limit already allows for delays | BR-032 |
| Q-4 | The monitoring state is kept in memory. After a restart of the monitoring, a failure that is still going on is reported once more. | Accept for the mock-up | data-objects.yaml |
| Q-5 | Language of the failure alerts (staff read them) | Slovak; the texts live in `config/monitoring.json` and can be changed | DO-AlertEmailTemplate |

Noted, not blocking:

- Because all containers run on one Docker host, the status check cannot detect a failure of the whole host
  (technology-context.yaml); the model's separate Monitoring Node would.
- New elements: AI-InquiryProcessingStatus (status interface of the email assistant), DO-MonitoringState,
  ART-MonitoringImage; the email assistant (slice 2) gains the status interface – its format goes into the contract.
- After answering a test reply, the monitoring marks it as read in the monitoring mailbox (housekeeping only).

## Impact analysis

```yaml
change:
  mode: "PREPARE_SPEC"
  requirement: "R-CheckHostAvailabilityPeriodically"
  specification_baseline: "0.3.0"
  reason: "Third slice: monitoring (WP-DeployInquiryMonitoringAndAlerting)"
affected:
  goals: ["G-DetectHostAndEmailServiceAvailabilityFailures", "G-EnsureTimelyStaffNotificationOfDetectedFailures", "G-VerifyEmailResponseCapabilityWithinADefinedTimeLimit"]
  actors_roles: ["ROLE-HotelInquiryHandler"]
  business_processes: ["BP-MonitorEmailServiceAvaibilityAndResponseCapability", "BP-CheckServiceAvailability", "BP-TestInquiryProcessingViaEmail", "BP-SendFailiureAlert"]
  business_services: ["BS-ServiceMonitoringAndAlertingService"]
  application_services: ["AS-CoreSystemMonitoringService"]
  application_components: ["AC-InquiryServiceMonitoringApplication", "AC-NetworkClient", "AC-MailBoxClientVersionForMonitoring", "AC-InquiryProcessingApplication (modified: status interface)"]
  interfaces_contracts: ["AI-InquiryProcessingStatus (new)", "IFC-InquiryProcessing (extension in stage 6)"]
  data_objects: ["DO-MonitoringConfiguration", "DO-MonitoringState (new)", "DO-InquiryResponseRules (read-only)"]
  technology_elements: ["NODE-InquiryProcessingMonitoringContainer", "TS-InquiryProcessingMonitoringService", "ART-MonitoringConfigurationFileJSON", "ART-MonitoringImage (new)", "NODE-MonitoringNode (not separate)"]
  work_packages_deliverables: ["WP-DeployInquiryMonitoringAndAlerting", "D-EmailServiceWatchdog", "D-FailureNotificationSetup"]
  decisions: ["ADR-007 (new)", "ADR-002", "ADR-003", "ADR-004"]
  scenarios: ["SC-012-01..04", "SC-013-01..03", "SC-014-01..03"]
  tests: [] # stage 7
open_questions: []
```

## Navrhovaný výstup

| Draft | Appended to |
|---|---|
| `glossary.md` | `spec/glossary.md` |
| `requirements/*.yaml` | `spec/requirements/` |
| `business/actors-processes.yaml`, `business/scenarios/BSC-003-email-assistant-fails.md` | `spec/business/` |
| `application/*.yaml` | `spec/application/` (incl. the addition to AC-InquiryProcessingApplication) |
| `stories/US-012..US-014.md`, `stories/features/US-012..US-014.feature` | `spec/stories/` |
| `technology/*.yaml` | `spec/technology/` |
| `architecture/decisions/ADR-007-status-check.md` | `spec/architecture/decisions/` (status set by the team) |
| `traceability/traceability.yaml` | `spec/traceability/traceability.yaml` |

## Validation results

- All 48 element IDs exist in the model inventory or are marked `in_model: false` (3 new): PASS
- All 10 scenarios are referenced, and every referenced scenario exists: PASS
- All referenced business rules (BR-025, BR-028…BR-035) are defined: PASS
- All 12 YAML drafts parse: PASS
- Every scenario has an observable result: PASS

## Traceability summary

Driver → Goal → Requirement → Process → Business Service → Application Service → Component → Data Object →
Scenario is drafted in `traceability/traceability.yaml`.

## Decision required / ADR

- No open question.
- ADR-007 (status interface) is **Proposed**; the team sets it to Accepted.
