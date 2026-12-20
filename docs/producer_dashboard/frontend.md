# Frontend

## Routes

Each route exists in both languages: `/dashboard` and `/en/dashboard`.

| Path | Name | Meta |
| --- | --- | --- |
| `/dashboard` | `Dashboard` (Overview) | `requiresAuth`, `producerOnly` |
| `/dashboard/profile` | `DashboardProfile` | `requiresAuth`, `producerOnly` |
| `/dashboard/establishment` | `DashboardEstablishment` | `requiresAuth`, `producerOnly` |
| `/dashboard/facilities` | `DashboardFacilities` | `requiresAuth`, `producerOnly` |
| `/dashboard/requests` (`?facility=` opens the form on it) | `DashboardRequests` | `requiresAuth`, `producerOnly` |
| `/dashboard/quotations` | `DashboardQuotations` | `requiresAuth`, `producerOnly` |
| `/dashboard/contracts` | `DashboardContracts` | `requiresAuth`, `producerOnly` |
| `/dashboard/not-linked` | `DashboardNotLinked` | `requiresAuth` |

The pages are listed in `dashboardPages` (`config/site.ts`): the overview, then two groups, Operations (the
journey's pages: Facilities, Service requests, Quotations, Contracts) and Account (My details, Establishment).

## The look

The dashboard wears the website's identity (docs/frontend/branding.md): every page opens with
`DashboardHeading`, a white panel with the site's diagonal silver shards and dots, the red section tag (the page's
menu group; the producer's stage on the overview), the title and intro. Panels and list cards rise into place as a
page opens (`.dash-rise` in `assets/styles/components.css`: movement only, never hidden, none with reduced motion).

The Requests, Quotations, Contracts and Facilities pages show their records in a grid or a list (CON-P021 rules
5-8): a switch at the end of the filter bar (Facilities, which has none: in the title panel). A grid until the user
chooses; the choice is kept per user and page on the server ([api.md](api.md), `save_view`).

Requests filter by facility, service and status, on the server; Quotations and Contracts by facility and status, in
the browser (`composables/useRecordFilters.ts`). Filters that match nothing say so, with "Clear filters"
(CON-Q139); a page with no records shows no filter bar.

The overview (`get_overview`, kept in `stores/dashboard.ts`) is organised around what the producer does next:

- **the next step**, beside the title: the most pressing of `next_steps` (a contract to pay, with what is still to
  pay, landing on its payment panel, or on its transfer form when it can't be paid online; a bank transfer under
  review; a contract to sign, opening it; a contract or a quotation to answer;
  a clarification to give; a first facility or request), or "up to date";
- **the journey**: Facility → Request → Quotation → Contract, each card counting up to its page's count, with its
  latest record and status, and opening its page (`JourneyStage.vue`);
- what **also waits**, the **latest contracts**, and **recent activity** (the latest notifications).

The layout loads the overview again on every dashboard page, so the menu shows each journey page's count and a red
dot where something waits for the producer, and they follow what the producer just did.

## Guard (`router/guards.ts: installAuthGuard`)

It only picks the page. Data access is the server's job.

1. The cookie answers for guests. For anyone else, the server confirms
   (`stores/user.ts` → `get_session_user`).
2. A guest is sent to Login with `redirect-to`.
3. Staff are sent to the Desk.
4. A `producerOnly` page without a producer goes to the not-linked page.
5. Once linked, the not-linked page goes to the dashboard.

## Files

Each file and its role: [frontend-files.md](frontend-files.md).

## The first step: the facility

A producer starts by registering its facility; everything else (requests, then quotations and contracts) is
for one. `get_session_user` returns the producer's `facilities` count, and while it is 0:

- the guard sends the overview (`/dashboard`, where every login lands) to the Facilities page;
- the Facilities page opens the new-facility form with a "start here" notice;
- once the first facility is saved, it offers the next step, a service request for it
  (`/dashboard/requests?facility=…`), and reloads the session so the overview opens again.

The menu follows the same order: Overview, then Facilities, Service requests, Quotations and Contracts, then My
details and Establishment.
