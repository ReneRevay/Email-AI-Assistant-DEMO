# Glossary – rule management (approved by Rene Revay, 2026-11-22)

Each term has one meaning. 
## Rule

One piece of hotel information or one pricing setting that the email assistant must follow when it answers
guests. Every rule belongs to exactly one rule category.

- IDs: DO-InquiryResponseRules, BO-AutomatedInquiryResponsePolicy
- Do not use as a synonym: template, config entry

## Rule category

The kind of a rule: hotel information, opening hours, room price, event, service, or pricing settings.

## Rule set

All rules together; the hotel's single source of truth for automated answers.

The rule set never contains the current availability or booking status of rooms.

- IDs: DO-InquiryResponseRules (data), ART-InquiryResponseRulesFileJSON (stored file)
- Do not use as a synonym: database, configuration

## Base price

The price per night in EUR for one room type, set by the manager. AI-adjusted prices are derived from it.

## Event

A dated happening near the hotel (e.g. a festival) that raises demand for rooms. It has a name, a start date,
an end date and a description.

## Event pricing window

The number of days before an event's start date from which prices may be raised. One value for all events.

## Maximum event price increase

The highest percentage by which an AI-adjusted price may exceed the base price while an event is within the
event pricing window or ongoing. One value for all events.

## Service

Something the hotel offers guests (e.g. pool, breakfast, sauna, gym) together with whether and when it is
available.

## System section

The part of the rule set that only developers maintain (e.g. the reply to the monitoring test email). It is
never shown to or changeable by any user.

## Version

A counter of a rule that increases with every change. It is used to detect that a rule was changed meanwhile.

## Change history entry

A record of one change of a rule: who changed it, when, which rule, the old value and the new value. Entries are
never changed or removed.

- IDs: DO-RuleChangeHistory (new, not yet in the model)

## Inquiry email

An email from a guest or prospective guest asking the hotel something.

- IDs: BO-InquiryEmail, DO-Emails
- Do not use as a synonym: message, ticket

## Configured sender

The one email address whose unread emails the mock-up processes (set in the configuration, ADR-004). Emails from
other senders are not read by the email assistant.

## Monitoring sender

The separate email address from which the monitoring sends its test emails and to which the test reply goes back
(set in the configuration, ADR-004). It is used for nothing else.

## Automatic reply

A reply the email assistant sends without a person, using only the rule set.

- IDs: BO-GeneratedAnswer
- Do not use as a synonym: AI answer, bot message

## Escalation

Leaving an inquiry email for hotel staff: no reply is sent, the email stays unread and gets the label
"Needs review".

- Do not use as a synonym: forwarding, rejection

## Needs review

The Gmail label that marks an escalated inquiry email for hotel staff.

## Quoted price

A room price per night that an automatic reply states. It must match the base price, or the base price increased by
the maximum event price increase during the event pricing period.

## Event pricing period

The days on which the event price increase applies (BR-012, refined by BR-020).

## Monitoring test email

An email from the monitoring sender with the subject "Email Assistant Monitoring Test Email" that tests whether
the email assistant answers. It is answered with the fixed reply from the system section, without AI.

## Email processing record

The record that an inquiry email was handled: when, how (automatic reply, escalation, test reply) and why.

- IDs: DO-EmailProcessingRecords, ART-ProcessedEmailsSQLite, BO-InquiryHandlingRecords

## Status check

A short request from the monitoring to the email assistant ("are you alive?"). The answer says when the email
assistant last checked the mailbox successfully. No answer means the email assistant's container is down.

- IDs: AI-InquiryProcessingStatus (new), AC-NetworkClient
- Do not use as a synonym: health check, heartbeat


## Test reply

The email assistant's answer to a monitoring test email. It refers to the test email (In-Reply-To) and contains the
reply from the system section of the rule set.

- IDs: DO-ExpectedTestResponse (kept in the system section, ADR-003)

## Failure

A state in which the email assistant is not available or does not answer test emails correctly in time. A failure
starts and ends; staff are told once when it starts and once when it ends.

## Failure alert

The email that tells hotel staff that a failure started (or ended), what failed and since when.

- IDs: DO-AlertEmailTemplate, BP-SendFailiureAlert
- Do not use as a synonym: warning, log entry

## Alert recipient

The email address that receives failure alerts (set in the configuration).

## Monitoring configuration

The non-secret settings of the monitoring: test email text, alert texts, intervals and the time limit.

- IDs: DO-MonitoringConfiguration, ART-MonitoringConfigurationFileJSON, BO-MonitoringSettings
