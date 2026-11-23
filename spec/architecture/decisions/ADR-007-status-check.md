# ADR-007 Availability check through a status interface of the email assistant

## Status
Accepted (Rene Revay, 2026-11-23)

## Context
R-CheckHostAvailabilityPeriodically and R-CheckEmailServiceAvailability need a regular check that the email
assistant's container is alive and still checks the mailbox. The Cooperation view shows the Network Watchdog sending
a "connectivity check request" to the monitored side and receiving a "monitoring status".

## Options
1. **Status interface:** the email assistant answers a small HTTP request over the Docker network with the time of its
   last successful mailbox check; no answer means the container is down.
2. **Heartbeat file:** the email assistant writes the time of each mailbox check into a shared volume; the monitoring
   reads it.
3. **Docker API:** the monitoring asks Docker for the container state (needs access to the Docker socket).

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-23).

## Consequences
- Matches the model's request/response flow and keeps working if the monitoring moves to a separate Monitoring Node.
- A "simple ping": no answer = container down; an old last mailbox check = email assistant stuck or mailbox
  unreachable.
- The email assistant gains a small HTTP interface (AI-InquiryProcessingStatus, new) that is reachable only inside
  the Docker network; its format becomes part of the interface contract (stage 6).
- Option 2 would only work on one host; option 3 would give the monitoring control over Docker.

## Related elements
AC-NetworkClient, AC-InquiryProcessingApplication, AI-InquiryProcessingStatus, INT-010, R-CheckHostAvailabilityPeriodically,
R-CheckEmailServiceAvailability, BR-028
