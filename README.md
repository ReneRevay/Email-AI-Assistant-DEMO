# Tilia – automated email assistant (SDD package)

Specification-Driven Development package for the semester project *Automatizovaný e-mailový asistent pre
hotel Tilia* (AIS, FIIT STU). The architecture is modelled in Sparx EA (`tilia_migration.qea`, kept outside
this repository). This repository holds the specification package for one end-to-end slice and, later, the
mock-up that realizes it.

- Method: `SDD_framework_pre_studentov_v4.pdf`
- Layout and formats: `SDD_PROJECT_TEMPLATE_v4.pdf`
- AI rules: [AGENTS.md](AGENTS.md) (AI rules 4.0)
- Package contents and status: [spec/manifest.yaml](spec/manifest.yaml)

## Status

Slices in order: rule management → inquiry answering → monitoring (`spec/manifest.yaml`).

| Gate | Stage | Rule management | Inquiry answering | Monitoring |
|---|---|---|---|---|
| 1 | Problem, motivation, solution boundary | passed (Rene Revay, 2026-11-22) | open | open |
| 2 | Business process and service | passed (Rene Revay, 2026-11-22) | open | open |
| 3 | Application services and components | passed (Rene Revay, 2026-11-22) | open | open |
| 4 | Behaviour, rules, scenarios | passed (Rene Revay, 2026-11-22) | open | open |
| 5 | Technology and deployment context | passed (Rene Revay, 2026-11-22) | open | open |
| 6 | Contract approved | passed – API-RuleManagement 0.1.0 (Rene Revay, 2026-11-22) | open | open |
| 7 | Implementation, verification, baseline | open | open | open |

## Workflow

1. Choose the slice and record it in `spec/manifest.yaml` (`specification.slice`).
2. Export the relevant views from Sparx EA into `spec/architecture/views/` and register them in the manifest.
3. Fill in the authoritative files for the slice (stages 1–5).
4. Run the AI modes one at a time with the prompts in `spec/prompts/`:
   PREPARE_SPEC → DESIGN_CONTRACT → (human approval) → IMPLEMENT_CHANGE → VERIFY_CHANGE.
5. Open one pull request with specification, contract, code, tests and traceability; tag the new baseline.

Every approval records the person or team role, the date, the version and what was approved.

## Team

Radovan Semjon, René Revay
