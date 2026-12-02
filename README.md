# Tilia – automated email assistant for a hotel

Semester project *Automatizovaný e-mailový asistent pre hotel Tilia* (AIS, FIIT STU), developed with
**Specification-Driven Development (SDD)**. The repository contains two things:

1. **The specification package** (`spec/`) – requirements, business rules, scenarios, architecture views,
   decisions (ADRs) and approved contracts for the email assistant, derived from an ArchiMate model in Sparx EA.
2. **A working mock-up** (`src/`) – three Docker containers that realize the specification end to end, with
   automated tests that run the specified scenarios directly.

> **This is a mock-up, not a production system.** It demonstrates the architecture with substitute services
> (Gmail instead of the hotel's mail server, Claude instead of an on-premises language model, no PMS connection).
> See [Limitations](#limitations-of-the-mock-up) before using it with real data.

## What it does

The hotel receives many routine guest emails (check-in time, prices, parking, breakfast …). The assistant answers
the standard ones automatically from hotel-approved information and hands everything else to staff.

| Part | What it does |
|---|---|
| **Rule management** (`rule-config`, port 8000) | Web application and REST API where the manager maintains the *rule set* – the single source of truth: hotel information, room prices, events and event pricing. The receptionist can only read. Every change is recorded in a change history. |
| **Inquiry answering** (`inquiry-processing`) | Checks the mailbox every 15 s. For each unread email from the configured sender it asks the language model for a reply based **only** on the rule set, validates the reply (prices, cited rules, format) and sends it. Questions it cannot answer reliably – availability, bookings, anything outside the rule set, or a reply that fails validation – are escalated: no reply, the email stays unread and gets the label **"Needs review"**. |
| **Monitoring** (`monitoring`) | Every 30 s checks that the email assistant is alive (status interface), every 60 s sends a test email and expects the correct reply within 45 s. On a failure – and again when it ends – it emails an alert to staff (in Slovak). |

## Quick start

Requirements: Docker Desktop (Compose v2), and for inquiry answering and monitoring the mail accounts and a
Claude token described below.

```bash
cp config/users.example.json config/users.json   # set the passwords of the two demo users
cp .env.example .env                             # fill in the values, see "Configuration"
docker compose up -d --build
```

- Rule management: http://localhost:8000 (log in as `manager` or `receptionist`), API docs at http://localhost:8000/api/docs
- Logs: `docker compose logs -f inquiry-processing` and `docker compose logs -f monitoring`

The rule configuration container starts even without `.env`; the other two need their values in it.

### Try it

1. Log in as manager and look at or edit the rules. A new installation starts with the **invented demo rules** from
   `config/rules.initial.json` – not the real hotel's information.
2. Send an email from the configured sender to the assistant's mailbox, e.g. *"What time is check-in?"*. A reply
   arrives within about a minute; a question about free rooms is escalated with the label "Needs review".
3. Monitoring demo: `docker compose stop inquiry-processing` – a failure alert arrives after about a minute;
   `docker compose start inquiry-processing` – recovery messages follow.

| Command | Effect |
|---|---|
| `docker compose stop` / `start` | stop / start the containers; data kept |
| `docker compose down` | remove the containers; data kept in the volumes `rules-data` and `inquiry-data` |
| `docker compose down -v` | remove the containers **and the data**; the next start uses the demo rules again |

## Configuration

All secrets and addresses come from `.env` (copy of [.env.example](.env.example)) and `config/users.json`. Both are
listed in `.gitignore` and `.dockerignore`, so they are never committed and never copied into an image.

| Variable | Used by | Meaning |
|---|---|---|
| `TILIA_GMAIL_ADDRESS` | inquiry processing, monitoring | Gmail address of the assistant's mailbox |
| `TILIA_GMAIL_APP_PASSWORD` | inquiry processing | Google **app password** of that account (not the account password; requires 2-step verification) |
| `TILIA_CONFIGURED_SENDER` | inquiry processing | The only address whose emails are answered – stands in for "guests" in the demo |
| `TILIA_MONITORING_SENDER` | inquiry processing, monitoring | Mailbox that sends the monitoring test emails |
| `TILIA_MONITORING_PASSWORD` | monitoring | Password of the monitoring sender's mailbox |
| `TILIA_ALERT_RECIPIENT` | monitoring | Who receives failure alerts |
| `CLAUDE_CODE_OAUTH_TOKEN` | inquiry processing | Long-lived token from `claude setup-token` (requires a Claude subscription) |
| `TILIA_CLAUDE_MODEL`, `TILIA_POLL_SECONDS`, `TILIA_TIMEZONE`, `TILIA_SESSION_SECRET` | optional | Model alias (`sonnet`), mailbox check interval (15 s), time zone (`Europe/Bratislava`), session secret for logins that survive restarts |
| `TILIA_MONITORING_SMTP_HOST`/`_PORT`, `TILIA_MONITORING_IMAP_HOST`/`_PORT` | optional | Mail server of the monitoring sender (default `smtp.centrum.sk:465`, `imap.centrum.sk:993`) |

Monitoring intervals, time limits and the alert texts are in [config/monitoring.json](config/monitoring.json).

### Mail providers

- **The assistant's mailbox is implemented for Gmail only.** The Mailbox Client connects to `imap.gmail.com` and
  `smtp.gmail.com` and marks escalated emails with a Gmail label through the Gmail IMAP extension (`X-GM-LABELS`).
  Another provider needs a new Mailbox Client (ADR-004); the rest of the application stays the same.
- The **monitoring sender** uses plain SMTP/IMAP; it defaults to centrum.sk and can point at any provider through the
  optional variables above.
- The assistant processes **only** unread inbox emails from the configured sender and the monitoring sender. All other
  emails in the mailbox – including private ones – are never read, answered or marked (BR-016).

### Email addresses in this repository are placeholders

No real address is committed. Tests use `@example.com` / `@example.org` addresses, `.env.example` is empty and the
demo users in `config/users.example.json` have placeholder passwords. You must supply your own accounts in `.env`.

## Proposed architecture

The target architecture is an ArchiMate model in Sparx EA (`tilia_migration.qea`, kept outside this repository).
Exported views are in [spec/architecture/views/](spec/architecture/views/) – start with the
[Layered Viewpoint](spec/architecture/views/B-01-layered.png) and the
[Technology Viewpoint](spec/architecture/views/technology/B-01-technology.png).

Everything runs **on the hotel's premises** so guest emails never leave the hotel:

- **Main services server** with three containers on Docker Engine:
  - *Rule Configuration Container* – Inquiry handling rules configuration application (web frontend, backend API,
    Configuration Editor and Reader, Updated Rules Validator); owns the rule set and its change history.
  - *Inquiry Processing Container* – Inquiry Processing Application with the Mailbox Client, the Validator for
    Generated reply, the Horec Client and the status interface.
  - *SLM Container* – an open-weight small language model (Qwen3 8B) that drafts replies from the rule set only.
- **Monitoring Node**, separate from the main server, with the Inquiry Service Monitoring Application and its own
  Monitoring Configuration (test email, expected test reply, alert templates, parameters).
- **External services:** the hotel's mail server (Tilia Email Domain Service) through the Tilia Mail Interface, and
  **Horec PMS** through the Horec API for availability and booking data.

The mock-up keeps the component boundaries and contracts of this architecture and replaces only what was not
available to the team:

| Target architecture | Mock-up | Decision |
|---|---|---|
| Hotel mail server | Gmail mailbox; centrum.sk accounts as configured and monitoring sender | [ADR-004](spec/architecture/decisions/ADR-004-gmail-mailbox.md) |
| On-premises SLM (Qwen3 8B) in its own container | Claude, called through the Claude Code CLI in the inquiry processing container | [ADR-005](spec/architecture/decisions/ADR-005-claude-as-language-model.md) |
| Horec PMS connection | Not built; availability and booking questions always go to staff | [ADR-006](spec/architecture/decisions/ADR-006-no-horec-connection.md) |
| Separate Monitoring Node | All containers on one Docker host | [ADR-002](spec/architecture/decisions/ADR-002-technology-stack.md) |
| Expected test reply in Monitoring Configuration (copy in the rules file) | Kept once, in a hidden system section of the rule set read by both containers | [ADR-003](spec/architecture/decisions/ADR-003-system-section-in-rule-set.md) |
| Hotel staff accounts | Two fixed demo users from `config/users.json` | [ADR-001](spec/architecture/decisions/ADR-001-mockup-login.md) |

Specification elements that exist only because of the mock-up are tagged `mockup_deviation` in the YAML files.

## Limitations of the mock-up

- **Privacy:** guest emails and the rule set are sent to an external AI service (Claude). This is acceptable only for
  the demo, where just the configured sender's emails are processed. Do not point it at a real guest mailbox.
- **One sender only:** real guests are simulated by one configured address; everyone else is ignored.
- **Gmail-specific:** the "Needs review" marking relies on Gmail labels; the assistant's mailbox works only with Gmail.
- **No availability or booking answers:** without the PMS connection these questions are always escalated.
- **Monitoring on the same host:** the status check cannot detect a failure of the whole Docker host.
- **Monitoring state in memory:** after a restart of the monitoring container, a failure that is still going on is
  reported once more.
- **Simple login:** fixed users, no password change, no account management, no session timeout.
- **Non-idempotent create:** retrying a failed "create rule" request can create the rule twice; the manager deletes the duplicate.
- **Variable AI answers:** replies can differ between runs. Fixed validation checks (prices, cited rules) and escalation
  keep wrong prices and unconfirmed information away from the recipient, but wording is not deterministic.
- **Demo timing:** the mailbox is checked every 15 s (instead of 60 s) so the demo is quick; this costs more mail and AI calls.
- **Demo data:** `config/rules.initial.json` is invented, and the alert texts are in Slovak.

## Run the tests

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt     # Linux/macOS: .venv/bin/pip
.venv/Scripts/python -m pytest
```

The default run needs no accounts or network: mail and the language model are replaced by test doubles. The
acceptance tests execute the Gherkin scenarios in [spec/stories/features/](spec/stories/features/) directly, and
contract tests check the code against the approved contracts. `pytest -m live` additionally calls the real Claude
(and Gmail, if the `.env` values are set in the environment).

## Repository layout

| Path | Contents |
|---|---|
| `src/rule_config/` | Rule management: FastAPI backend, Jinja2 frontend, rule store and validator |
| `src/inquiry_processing/` | Email assistant: mailbox client, language model client, reply validator, processing records, status interface |
| `src/monitoring/` | Monitoring: network client, mailbox client, failure logic |
| `config/` | Demo rule set, monitoring settings, example users |
| `spec/manifest.yaml` | Index of the specification package: version, baselines, which file holds what |
| `spec/requirements/`, `spec/business/`, `spec/application/`, `spec/technology/` | Requirements, business rules, processes, components, data objects, deployment |
| `spec/stories/` | User stories and Gherkin scenarios |
| `spec/contracts/approved/` | Approved API and interface contracts with their mapping and approval records |
| `spec/architecture/` | Exported EA views, ADRs, reuse catalogue, migration context |
| `reports/` | AI work reports per slice: PREPARE_SPEC, DESIGN_CONTRACT, VERIFY_CHANGE |
| `tests/` | Unit, contract, architecture and acceptance tests |
| `AGENTS.md` | Normative rules for AI assistants working on this repository (SDD AI rules 4.0) |

## Development method and status

The work followed the SDD method (`SDD_framework_pre_studentov_v4.pdf`, layout from `SDD_PROJECT_TEMPLATE_v4.pdf`).
Each slice passed seven human approval gates; AI assistants worked in one mode at a time
(PREPARE_SPEC → DESIGN_CONTRACT → human approval → IMPLEMENT_CHANGE → VERIFY_CHANGE) under [AGENTS.md](AGENTS.md).

**Specification baseline 1.0.0** (git tag `baseline-1.0.0`): all three slices specified, contracted, implemented
and verified. The tag also covers the later synchronisation with the EA model (re-exported views, `in_model` and
`mockup_deviation` markers) and this README.

| Gate | Stage | Rule management | Inquiry answering | Monitoring |
|---|---|---|---|---|
| 1 | Problem, motivation, solution boundary | passed 2026-11-22 | passed 2026-11-23 | passed 2026-11-23 |
| 2 | Business process and service | passed 2026-11-22 | passed 2026-11-23 | passed 2026-11-23 |
| 3 | Application services and components | passed 2026-11-22 | passed 2026-11-23 | passed 2026-11-23 |
| 4 | Behaviour, rules, scenarios | passed 2026-11-22 | passed 2026-11-23 | passed 2026-11-23 |
| 5 | Technology and deployment context | passed 2026-11-22 | passed 2026-11-23 | passed 2026-11-23 |
| 6 | Contract approved | API-RuleManagement 0.1.1 | IFC-InquiryProcessing 0.1.1 | API-InquiryProcessingStatus 0.1.0, IFC-Monitoring 0.1.0 |
| 7 | Implementation, verification, baseline | baseline 0.2.0 | baseline 0.3.0 | baseline 1.0.0 |

All gates were approved by Rene Revay; verification reports are in [reports/](reports/).

## Team

Radovan Semjon, René Revay
