# ADR-003 Reply to the monitoring test email lives in the system section of the rule set

## Status
Accepted (Rene Revay, 2026-11-22)

## Context
Monitoring sends a test email and expects a fixed reply. The model places the Expected Test Response in the
Monitoring Configuration (Monitoring Configuration File (JSON) on the Monitoring Node). The inquiry processing
application must know the reply to send it, and monitoring must know it to compare.

## Options
1. Keep the reply in a hidden system section of the rule set (Inquiry Response Rules); the inquiry processing
   container and the monitoring container both read it from the shared rule set file. The test email itself is
   defined in the monitoring code.
2. Keep the expected reply only in the Monitoring Configuration as modelled, and a copy for the inquiry processing
   application elsewhere.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-22) to keep one source of truth.

## Consequences
- One place for the reply; no risk of two copies diverging.
- Deviates from the model: Expected Test Response moves from Monitoring Configuration to Inquiry Response Rules;
  the monitoring container also reads the rule set file (read-only).
- The rule configuration application must never show or change the system section (R-ProtectSystemSection, BR-007).

## Related elements
R-ProtectSystemSection, BR-007, DO-InquiryResponseRules, ART-InquiryResponseRulesFileJSON, Monitoring Configuration,
Expected Test Response, AC-InquiryServiceMonitoringApplication
