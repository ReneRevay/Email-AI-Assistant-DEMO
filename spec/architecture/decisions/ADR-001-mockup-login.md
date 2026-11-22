# ADR-001 Simple login with fixed users for the mock-up

## Status
Accepted (Rene Revay, 2026-11-22)

## Context
R-OnlyAuthorizedStaffMayModifyHotelReferenceData requires that only the manager changes rules and the
receptionist only reads them (BR-008). The hotel has no identity provider in the model, and the mock-up is a
presentation of the architecture, not a production system.

## Options
1. Fixed users (manager, receptionist) with passwords from a configuration file that is not committed; login
   page and session in the rule configuration application.
2. Integrate an external identity provider (e.g. the hotel's mail accounts).
3. No login; the role is chosen in the interface.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-22).
Users and passwords come from an environment/config file outside the repository (QR-003).
A session ends at logout or when the browser is closed; there is no automatic timeout (confirmed by the team).

## Consequences
- Simple to build and demonstrate; satisfies BR-008 inside the mock-up.
- Not suitable for production: no password change, no account management.
- Option 3 would not satisfy R-OnlyAuthorizedStaffMayModifyHotelReferenceData.

## Related elements
R-OnlyAuthorizedStaffMayModifyHotelReferenceData, BR-008, QR-003, AC-WebApplicationBackend, AI-WebGUI
