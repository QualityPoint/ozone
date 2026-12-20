# Producer Dashboard

Ozone's website has two kinds of user, as in ERPNext:

| User | Frappe user type | Works in |
| --- | --- | --- |
| **Ozone's team** (the Company and its employees) | System User | The Desk (`/desk`) |
| **Producer**: the client, as a Lead or a Customer | Website User | This dashboard (`/dashboard`, `/en/dashboard`) |

The dashboard works like **ERPNext's customer portal**. Producers have no DocType permissions.
ozone's own API scopes every answer to the producer's records. It works on **naqel**'s doctypes
(Facility, Service Request, Service, Service Setup, ISIC Classification), so ozone requires the
naqel app (`required_apps` in `hooks.py`).

Ported from hawya's `naqel` branch (`apps/hawya`, its `docs/producer_dashboard/`), adapted to
today's naqel:

| hawya | ozone, on naqel |
| --- | --- |
| Service Type, License Type, Identification Number | Service, Service License, Government ID |
| Service Settings | Naqel Settings (Services tab) |
| Main facility and branches | One facility per site, no annexes (naqel's CON-P012); each branch is a facility of its own |
| The request's waste configuration (regional or not), conversion factor | The Service Setup only (service + the facility's activity): it decides the units and the waste types |
| — | The request's **waste types**: each type's default wastes stay, the producer adds others of the type |
| `Facility.has_website_permission` | A `has_website_permission` hook in ozone |

See also [notifications.md](notifications.md): what tells the producer in its dashboard.

## Status

| Part | Covers | State |
| --- | --- | --- |
| Server | Who a producer is, access rules, the `ozone.api.auth`, `ozone.api.portal` and `ozone.api.site` endpoints, the Lead → Customer carry-over | Done |
| SPA | Sign-up, the login pages' redirects, the dashboard frame, Overview, My details (with a picture), Establishment, Facilities (address, map, address document, activity), Service requests (with waste types; drafts edited and sent; the clarification comments) | Done |
| Next | Quotations and contracts pages (listed as "soon"); server tests (below) | |

## Before producers can sign up and add facilities

- **Sign-up:** Website Settings → *Disable Signup* must be off (it is on, on naqel.local), and an
  outgoing Email Account must exist for the welcome email. Portal Settings → *Default Role* may give
  new accounts a role.
- **Facilities:** an ISIC activity (a leaf of the ISIC Classification tree), a street, city and
  country. The pin and the address document when Naqel Settings requires them ("Facility Must Have
  Pinned Location On Map", "Requires Address Document Upload"); naqel refuses a facility that repeats
  another's site within the Duplicate Site Perimeter. The naqel functions Ozone uses are listed in
  [../architecture/contracts.md](../architecture/contracts.md).
- **Requests:** a Service Setup for the service and the facility's activity, with default wastes for
  each waste type (naqel requires them).
- **Request lifecycle:** a request is Open once saved, and the producer can change it, its facility and service kept,
  until a quotation or contract follows (CON-P014; never submitted: naqel works it by status,
  `naqel.utils.request_status`). A desk user who may write Service Requests asks for clarification when needed (Require
  Clarification, with the question added to the comments), the producer answers in the dashboard (which marks it
  Clarified: only the client's answer does), and the desk makes the Service Quotation (the request becomes
  Quotation). The desk calculates and
  prices it, then sends it to the client (Open, or Revised when sent again), who accepts it, asks for a revision or rejects it (the message of a revision request or a rejection goes into its comments, and a rejection Withdraws the request; the client only reads them otherwise). See naqel's
  `docs/modules/naqel_contracting/service_request.md`.
- **Documents:** each Service lists the documents it requires (Service → Registration Documents). The
  first request for a facility asks for one of them, with its number and uploaded file, and saves it in the
  **Facility's** credentials through naqel's rule (`naqel.utils.registration.set_registration_document`, the same
  as the desk's **Add Registration Document**, where the file is optional); later requests, and the desk's
  quotations, find it there. Naqel Settings no longer has a facility-credential policy.

## Docs

Each file covers one concern.

| File | Concern |
| --- | --- |
| [identity.md](identity.md) | Who a producer is, and which records are theirs |
| [accounts.md](accounts.md) | How a producer's account comes to exist |
| [access.md](access.md) | What a producer may read and write, and how the server enforces it |
| [routing.md](routing.md) | Where a login goes, for staff and for producers |
| [api.md](api.md) | Each server method the dashboard calls |
| [frontend.md](frontend.md) | The dashboard's routes, guard, layout and pages |
| [frontend-files.md](frontend-files.md) | Each frontend file and its role |
| [testing.md](testing.md) | The automated tests and the manual check |

The login pages themselves are in [../frontend/auth.md](../frontend/auth.md).
