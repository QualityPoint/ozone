# Testing

## Automated

| Where | What |
| --- | --- |
| `frontend/src/components/auth/__tests__/authHelpers.test.ts` | Where a login goes, by user type and language. Safe redirects (hawya's tests) |
| `frontend/src/router/__tests__/routes.test.ts` | The routes in both languages, with their meta |

```bash
cd frontend && yarn type-check && npx biome check . && yarn test:run
```

**Server tests** run on a test site with naqel and ozone (naqel-test.local), never on naqel.local, a development site
(ERPNext's test bootstrap commits test companies and settings):

| Where | What |
| --- | --- |
| `ozone/tests/test_requests.py` | A request is Open once saved, never submitted; it is changed while Open, Require Clarification or Clarified, its facility and service kept; an answer makes it Clarified; the producer is alerted when asked to clarify |
| `ozone/tests/test_quotations.py` | An Open or Revised quotation accepted, sent back for a revision with what to change, or rejected with its reason (one comment each, a rejection's request Withdrawn); no message, past its Valid Till or another answer refused; the reason shown, the producer's or recorded on its behalf, read from naqel's Rejection Reason whatever the comments say; Rejected and Expired quotations still listed; the alert on Revised; the overview's step only within the Valid Till; a thread comment's plain text keeping its lines |
| `ozone/tests/test_facilities.py` | A facility saves as one site with its address document (no tree fields, even when sent); one without it is refused while Naqel Settings requires it, and may wait while not; another user's file is refused; the form's rules come from Naqel Settings; a request carries no annexes (CON-S025) |
| `ozone/tests/test_contracts.py` | A contract's entry carries no payment; a draft isn't listed, whatever its Service requires; the overview's contract step is to sign, never to pay; only the issued alert is hooked, and it alerts the producer (CON-S024) |
| `ozone/tests/test_views.py` | A grid until chosen; a choice is one page's and one user's; an unknown page or view refused; `save_view` POST only (CON-S033) |
| `ozone/tests/test_filters.py` | The filters' facilities are the producer's own; every quotation status and Quotation; no Draft or Cancelled contract status; a contract's entry names its facility; `get_filter_options` only reads (CON-S039) |

They work on naqel's bare CRM rows (`naqel/tests/crm.py`) for a producer of its `_Test Customer`
(`ozone/tests/utils.py`), each test rolled back. hawya's `test_producer` and `test_portal_*` are not ported yet.

```bash
bench --site naqel-test.local run-tests --app ozone
```

## Manual (2026-10-15)

The server flow was run in rolled-back transactions on naqel.local, and the pages in headless Chrome as a demo
producer (`demo.producer@example.com`, a Lead; left on the site with its facility and request).

| Check | Result |
| --- | --- |
| Sign-up's Lead | One Lead and one Contact with `user` set; `get_session_user` returns the Lead as the producer |
| Facility from the form (Arabic): name, activity search, pasted location | Saved; region الورود from the pin; no rating anywhere (the desk's own) |
| Request from the form: service, size, start, duration, license, an added waste | An Open request from the producer's Lead, Service Setup resolved, end date 2027-04-30, the Recyclable defaults kept with Clear Glass added |
| Request again for a facility and service that already has a request (an Open one, or one whose quotation is cancelled) | Refused as soon as both are chosen, naming the request; once the Desk cancels that request, the form opens |
| Change an Open request from the list, Save changes | The form opens on its values (size, dates, wastes), its facility and service locked; "Your changes are saved. Ozone's team sees them on your request." (Mockup 16 Board 3) |
| A desk user asks for clarification, then the producer sends an answer | The row is outlined in red, its comments open with the question; after Send clarification the row is Clarified, the answer box closes, and the answer appears as "You" and in the Desk timeline. The Desk has no Clarified button; it asks again or makes the quotation |
| Clarified, then Create → Service Quotation in the Desk | The request is Quotation; deleting its only quotation brings it back to Under Process |
| Create → Service Quotation, set the collection mechanism and frequency, Calculate Service Price, save | The Service Setup and wastes come from the request; containers priced per rental period (4 ياردة at 650 SAR/month, twice a day → 1,300 × 3 months = 3,900) |
| Send to Client, then the request in the dashboard | The quotation opens under the request: amount, period, mechanism and "مرتان كل يوم", the report in Arabic without container types; with Container Deployment, the container type shows |
| Attach files to a clarification answer (a PDF and a picture), remove one, send; send with files only | The answer shows its files as links that open; the Desk shows them in the record's attachments and linked in the timeline comment. A file-only answer is sent; an empty one is refused. With Max Attachments 5 (the request's documents included), Attach files goes once it is full, and more files are refused |
| Reject without a reason / with one; Send Again; Accept (with text typed in the reason box) | Refused / Rejected with the reason in the Desk timeline / Open again / Accepted, no comment added. The quotation's conversation has no answer box |
| A party or status sent by the client | Ignored |
| Another producer's facility | "Not permitted." |
| `/en/dashboard/requests` | English labels, the request listed |
| `/signup` with sign-up off | The "not available" notice |
| Staff on `/dashboard` | Sent to `/desk` |
