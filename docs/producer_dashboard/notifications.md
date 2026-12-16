# Notifications

What Ozone's team does on a producer's records tells the producer in its dashboard: a bell in the top bar
(`NotificationBell.vue`) with the unread count, each notification opening its page and marked read. Dashboard only:
nothing is e-mailed.

## What notifies

| Event | Hook (`ozone/notifications.py`) | Opens |
| --- | --- | --- |
| A quotation sent to the producer (Open), waiting for its answer | Service Quotation `on_update`: `quotation_sent` | Quotations |
| A quotation sent again revised (Revised) after the producer asked for a revision, with its own message (CON-P008 rule 1) | Service Quotation `on_update`: `quotation_sent` | Quotations |
| A Service Request it is asked to clarify | Service Request `on_update` (never submitted: naqel works it by status): `clarification_asked` | Requests |
| A contract issued (submitted) | Service Contract `on_submit`: `contract_issued` | Contracts |

No alert for a contract's payment or renewal until the contract's own payment and renewal are built (CON-S024; CON-S019,
CON-S018).

## How

- Each is Frappe's **Notification Log** of type **Alert**, which Frappe never e-mails (`get_skip_email_types`), for each
  website user of the party the record belongs to: a Customer's Portal Users, a Lead's Contacts' users
  (`producer.party_users`, the reverse of `get_producer`).
- Its subject is written in that user's language (`User.language`, else the site's): Arabic or English, from
  `ozone/translations/ar.csv`.
- Its `link` is the dashboard section it opens in (`SECTIONS`: quotations, requests, contracts); the frontend makes
  the localized path.
- The API: `get_notifications` (the latest 30 and the unread count) and `mark_notifications_read` (some, or all),
  only the session user's own (`ozone/portal/notifications.py`). The bell loads them when the dashboard opens, every
  minute, and when it is opened.

## Checked on naqel.local (2026-10-27, rolled back)

A Website User with Arabic as its language, in a Customer's Portal Users: a quotation sent, a request asked to clarify
and a contract submitted each wrote one Alert in Arabic, in its section; the API counted them unread, one fewer after
one was read, none after all; no e-mail queued. The issued alert is tested in `ozone/tests/test_contracts.py`.
