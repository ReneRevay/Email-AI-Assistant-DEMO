# ADR-006 No connection to Horec PMS in the mock-up

## Status
Accepted (Rene Revay, 2026-11-23)

## Context
The architecture lets the Inquiry Processing Application use hotel data from Horec PMS through the Horec Client and
Horec API (EC-S06), e.g. for availability. The mock-up has no access to Horec. By definition the rule set does not
contain availability or booking status (DO-InquiryResponseRules).

## Options
1. Do not build the Horec Client; escalate every availability or booking question to staff.
2. Build a stub with invented availability.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-23).

## Consequences
- Omission from the model: AC-HorecClient, AI-HorecAPI and the Horec PMS service are not realized.
- Availability and booking questions always go to staff (BR-022); guests never receive availability information
  that the system does not have.
- Adding Horec later means a new interaction and new rules; no other component changes.

## Related elements
AC-HorecClient, AI-HorecAPI, AS-ExternalServiceHorecPMSService, DO-InquiryResponseRules, BR-022
