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

**Specification baseline 1.0.0** (git tag `baseline-1.0.0`): all three slices specified, contracted, implemented and verified.

| Gate | Stage | Rule management | Inquiry answering | Monitoring |
|---|---|---|---|---|
| 1 | Problem, motivation, solution boundary | passed (Rene Revay, 2026-11-22) | passed (Rene Revay, 2026-11-23) | passed (Rene Revay, 2026-11-23) |
| 2 | Business process and service | passed (Rene Revay, 2026-11-22) | passed (Rene Revay, 2026-11-23) | passed (Rene Revay, 2026-11-23) |
| 3 | Application services and components | passed (Rene Revay, 2026-11-22) | passed (Rene Revay, 2026-11-23) | passed (Rene Revay, 2026-11-23) |
| 4 | Behaviour, rules, scenarios | passed (Rene Revay, 2026-11-22) | passed (Rene Revay, 2026-11-23) | passed (Rene Revay, 2026-11-23) |
| 5 | Technology and deployment context | passed (Rene Revay, 2026-11-22) | passed (Rene Revay, 2026-11-23) | passed (Rene Revay, 2026-11-23) |
| 6 | Contract approved | passed – API-RuleManagement 0.1.1 (Rene Revay, 2026-11-23; 0.1.0 on 2026-11-22) | passed – IFC-InquiryProcessing 0.1.1 (Rene Revay, 2026-11-23; 0.1.0 on the same day) | passed – API-InquiryProcessingStatus 0.1.0, IFC-Monitoring 0.1.0 (Rene Revay, 2026-11-23) |
| 7 | Implementation, verification, baseline | passed – verified, baseline 0.2.0 (Rene Revay, 2026-11-23) | passed – verified, baseline 0.3.0 (Rene Revay, 2026-11-23) | passed – verified, baseline 1.0.0 (Rene Revay, 2026-11-23) |

## Run the rule management mock-up

1. Copy `config/users.example.json` to `config/users.json` and set the passwords (this file is never committed).
2. Start Docker Desktop, then run `docker compose up -d --build`.
3. Open http://localhost:8000 and log in. The API documentation is at http://localhost:8000/api/docs.

The rule set and the change history live in the Docker volume `rules-data`; they survive stopping and restarting.
A new (empty) volume starts with the example rules from `config/rules.initial.json` – invented demo data, not the
hotel's real information – and with event pricing at 0 days / 0 % (BR-014).

| Command | Effect |
|---|---|
| `docker compose stop` | stops the container; data kept |
| `docker compose start` | starts it again |
| `docker compose down` | removes the container; data kept in the volume |
| `docker compose down -v` | removes the container **and the data**; next start uses the example rules again |

## Run the email assistant (inquiry answering)

1. Copy `.env.example` to `.env` and fill in: Gmail address and app password of the assistant's mailbox, the
   configured sender (inquiry emails), the monitoring sender (test emails) and `CLAUDE_CODE_OAUTH_TOKEN`
   (from `claude setup-token`). `.env` is never committed.
2. Run `docker compose up -d --build`. The email assistant checks the mailbox every 15 seconds.
3. Send an email from the configured sender. Watch it work with `docker compose logs -f inquiry-processing`.
   Escalated emails stay unread with the Gmail label "Needs review".

## Run the monitoring

1. Add `TILIA_MONITORING_PASSWORD` (centrum.sk password of the monitoring sender) and `TILIA_ALERT_RECIPIENT` to `.env`.
2. `docker compose up -d --build` starts all three containers. The monitoring checks the email assistant every 30 s,
   sends a test email every 60 s (reply expected within 45 s) and emails failure alerts and recovery messages in Slovak.
3. Demo: `docker compose stop inquiry-processing` – an alert arrives after about a minute; `docker compose start
   inquiry-processing` – recovery messages follow. Settings: `config/monitoring.json`. Log: `docker compose logs -f monitoring`.

## Run the tests

```
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

The acceptance tests run the scenarios in `spec/stories/features/` directly. `pytest -m live` additionally calls
the real Claude (and Gmail, if the `.env` values are set in the environment).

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
