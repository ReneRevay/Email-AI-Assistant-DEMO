# ADR-002 Python, FastAPI, Jinja2 and Docker Compose for the mock-up

## Status
Accepted (Rene Revay, 2026-11-22)

## Context
The Technology view runs each application in its own container on Docker Engine and shares the Inquiry Response
Rules File (JSON) between the Rule Configuration Container and the Inquiry Processing Container. The Application
Structure separates WebApplication Frontend and Backend with a Backend API. Stage 6 needs a contract for that API.

## Options
1. Python everywhere; FastAPI for the Backend API (generates an OpenAPI contract); Jinja2 server-rendered pages
   with a light CSS framework for the Frontend; both in one deployable app; Docker Compose; rule set file in a
   shared volume (read-write for the rule configuration container, read-only for consumers).
2. Python with Flask; HTML pages without a separate API contract.
3. Separate JavaScript frontend (e.g. React) and Python backend.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-22).

## Consequences
- The OpenAPI contract of the Backend API comes from the same code, so contract and code stay consistent.
- Frontend and Backend are separate modules in one container, not separate services; the component boundary
  from the model is kept as a module boundary (the framework does not require a service per component).
- Containers reach each other by service name on the Compose network; health endpoints serve monitoring (slice 3).
- Writes to the shared rule set file must replace the file in one step so readers never see a partial file (QR-002).
- The mock-up runs all containers on one Docker host instead of a separate Monitoring Node.

## Related elements
AC-InquiryHandlingRulesConfigurationApplication, AC-WebApplicationFrontend, AC-WebApplicationBackend, AI-BackendAPI,
NODE-RuleConfigurationContainer, SSW-DockerEngine, ART-InquiryResponseRulesFileJSON, INT-001..INT-004, QR-002
