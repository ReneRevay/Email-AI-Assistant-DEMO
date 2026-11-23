# ADR-004 Gmail as the mailbox of the mock-up, limited to one configured sender

## Status
Accepted (Rene Revay, 2026-11-23)

## Context
The architecture connects the Mailbox Client to the Tilia Email Domain Service (Microsoft mail server of the hotel)
through the Tilia Mail Interface (INT-006). The mock-up has no access to the hotel's mail server. The team uses a
personal Gmail account that also contains private emails.

## Options
1. Gmail over IMAP (read, mark, label) and SMTP (send) with an app password; only unread inbox emails from one
   configured sender are processed, plus monitoring test emails from a separate monitoring sender (own Gmail account,
   decided by the team 2026-11-23, matching the separate MailBox Client (version for monitoring) of the model).
2. Gmail, processing all unread inbox emails.
3. A dedicated test mailbox.

## Decision
Option 1 – chosen by the team (Rene Revay, 2026-11-23). The Gmail address, the app password, the configured
sender and the monitoring sender come from the `.env` file, which is not committed (QR-005).

## Consequences
- Deviation from the model: Gmail replaces the Tilia Email Domain Service for the mock-up; the Mailbox Client keeps
  its responsibility, so the hotel's mail server could replace Gmail later without changing other components.
- Private emails in the account are never read, answered, marked or labelled (BR-016).
- The monitoring test travels between two separate mailboxes, so it also proves that replies reach an outside
  address; strangers using the test subject get no reply (BR-025).
- The "Needs review" marking uses a Gmail label (IMAP extension); another mail server would need another marking.

## Amendment 1 (Rene Revay, 2026-11-23)
The configured sender and the monitoring sender are two separate accounts at another provider, centrum.sk
(creating additional Gmail accounts requires stricter verification). The email assistant's mailbox stays Gmail; the
centrum.sk accounts only send to it and receive its replies. centrum.sk offers no API, only standard SMTP and IMAP,
so the monitoring (slice 3) sends its test email and reads the reply over SMTP/IMAP of centrum.sk with the monitoring
account's password from `.env`. The decision itself is unchanged.

## Related elements
AC-MailboxClient, AI-TiliaMailInterface, AS-ExternalServiceTiliaEmailDomainService, INT-006, BR-016, QR-005
