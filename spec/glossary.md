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
