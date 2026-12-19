# Frontend files

The dashboard's files under `frontend/src/`, each with its role. Routes, the look and the guard are in
[frontend.md](frontend.md).

| File | Role |
| --- | --- |
| `layouts/DashboardLayout.vue` | Top bar (logo, producer, theme, language, logout), and the menu: at the side from `lg`, a scrolling row on phones. Saves the dashboard's language on the producer's User whenever it is set or switched (`set_language`, quietly: no CHANGED event), so Frappe speaks it to them everywhere (CON-Q120) |
| `components/dashboard/DashboardNav.vue` | The menu, from `dashboardPages`, in its groups, with the journey pages' counts and a red dot where something waits |
| `views/dashboard/OverviewView.vue` | The producer's stage (Lead or Customer) and name, its next step, the journey, what also waits, the latest contracts and recent activity (see [frontend.md](frontend.md), The look) |
| `components/dashboard/JourneyStage.vue` | One stage of the journey on the overview: its place, its count (counting up), its latest record |
| `stores/dashboard.ts` | The overview (`get_overview`), loaded by the layout on every page; `waiting`: the pages where something waits |
| `views/dashboard/ProfileView.vue` | My account (name, mobile), the party (read-only), addresses (add, edit) |
| `views/dashboard/EstablishmentView.vue` | The establishment: read-only details, and industry, market segment, website |
| `views/dashboard/FacilitiesView.vue` | The producer's facilities, each with its activity and a link to request a service, and the form: details, address, the address document (required when `requires_address_document`), location (pasted or on the map) |
| `views/dashboard/ContractsView.vue` | The Contracts page: the producer's contracts, or a pointer to Quotations while there are none. Each opens as it prints ("View contract"); an issued one waiting for the signature offers "Review and sign"; a signed one says by whom and when. One Awaiting Payment shows its payment (ContractPayment), offers "Pay online" first when the server allows it (usePayOnline; "Review and sign" then outlined, Mockup 11 Board 1) and "Report a bank transfer" (TransferForm) while none is under review; one Unsigned with its payment in says the payment is received. `?sign=<contract>` opens it to sign; `?pay=<contract>` lands on its payment panel, highlighted, when Pay online is offered, else opens its transfer form (the overview's next steps, CON-Q117) |
| `components/dashboard/ContractPayment.vue` | A contract Awaiting Payment (CON-S019, Mockup 11): "Before your contract takes effect" with Required, Received and To pay; or the transfer under review; or the last one refused with Ozone's reason |
| `components/dashboard/TransferForm.vue` | Report a bank transfer: the company's bank account and the reference to write, then the transfer's number, date, amount (prefilled with what is still to pay) and receipt (FileField), all required (`report_transfer`) |
| `composables/useTransferReport.ts` | The transfer report's form: `canReport` (a bank account, none under review), `newTransfer`, `transferErrors` and the sending (`useFormSubmit`) |
| `composables/usePayOnline.ts` | Pay Online (CON-S027): `canPayOnline` (the server's `can_pay_online`), `payLanding` (where `?pay=` lands: the panel or the transfer form) and `usePayOnline` (asks `pay_online` for the checkout and opens it in the same tab; a notice when it can't) |
| `components/dashboard/ContractDocument.vue` | A contract as it prints, in a native dialog: the print (`get_contract_print`) in a frame, without Frappe's print toolbar and scaled to the window's width; **Print** prints the frame at its own size (A4), and the browser's print dialog saves it as a PDF (no server PDF: naqel's docs/contract/printing/print-format.md, the PDF engine); beside it, for an issued contract waiting for the signature, the signing form (agreeing to the terms, the full name, the signature pad: `sign_contract`), or a note that a draft is signed once issued |
| `components/dashboard/SignaturePad.vue` | A pad to sign on with a finger, a pen or the mouse: dark ink on white in both themes, sharp at the screen's density; its model is the PNG data URL (null while empty) |
| `views/dashboard/QuotationsView.vue` | The Quotations page: the requests that have turned into a quotation, each with its sent quotations (QuotationPanel; one the producer can answer, `can_decide`, opens by itself and rings its card) or "being prepared". A request that ended with its quotation stays, with a line saying so: a closed Rejected one shows the producer's reason, an Expired one its Valid Till |
| `components/dashboard/QuotationPanel.vue` | A sent quotation under its request (open by default while it can be answered): the amount, the period, each set's collection (a waste type's, or the whole facility's; its waste type when there are several; the container only when deployed), the waste report, the notice of where it stands (Revised: answer by its Valid Till; Revision Requested; Accepted; Rejected with the reason, and Expired, or past its Valid Till, with its date: both link to raising a new request), the answer when it can be given (Accept, confirmed with the amount; Ask for a revision and Reject, each with its own box, whose message naqel requires: its refusal shows under the box) and the conversation, read only. Counts use `utils/format.counted` with plural forms in the messages (no vue-i18n placeholders) |
| `utils/quotation.ts` | What a quotation's panel says by status: `needsMessage` (mirrors naqel's `NEEDS_MESSAGE`), `statusKey` (a status as a message key, without spaces), `quotationNotice`, `isFinal` and `noticeKind` |
| `components/base/BaseNotice.vue` | A notice: `error` (red, announced at once), `success` (green), `warning` (amber: waiting on someone) or `neutral` (the site's tint: something ended) |
| `views/dashboard/RequestsView.vue` | The requests with filters, and the form to raise one or change a Draft (saved as a Draft, or sent). A Draft row offers Edit and Send (after a confirmation); a sent row its comments, where Send clarification answers the team (`clarifyRequest`): the row turns Clarified at once and its thread stays open on the answer |
| `components/dashboard/CommentThread.vue` | A record's comments with Ozone's team and the answer box (`load` and `send` props), with its files (Attach files: as many as the record's `attachments_left`, uploaded as picked, private; the types website users may upload): a request's (open by default while it requires clarification), a quotation's. It reads them again every 15 seconds while the tab is visible and when the producer returns to the tab, so the team's answers appear without a reload (a quotation's status changed meanwhile reloads its panel, which stays open) |
| `components/dashboard/FacilityMap.vue` | Leaflet map: click to drop the pin, drag to move it |
| `components/dashboard/FileField.vue` | Uploads a document (`services/http.ts: uploadFile`) and holds its URL |
| `utils/status.ts` | `statusBadge`: a status badge (requests, quotations, contracts, a facility's activity) in its DocType state's colour, as the server sends it (`status_color`), styled like the Desk's indicator pills |
| `utils/format.ts` | Numbers, money and dates as the whole dashboard shows them: Latin digits, the Gregorian calendar in Arabic too |
| `components/dashboard/DashboardHeading.vue` | A page's title panel (silver shards and dots, the red section tag), intro, `actions` under it and the main action (or the overview's next step) at its end |
| `components/dashboard/IsicPicker.vue` | Search and pick an ISIC activity |
| `components/base/BaseSelect.vue` | A select in BaseInput's look |
| `composables/useFormSubmit.ts` | How a form sends: errors after the first try, the server's own refusal text |
| `views/dashboard/NotLinkedView.vue` | "Being linked", with Ozone's contact buttons (`useContactActions`). Only for an account whose email is on a Customer's contact: any other is linked on arrival (`stores/user.ts` → `start_producer`) |
| `services/portal.ts` | Calls `ozone.api.portal` |
| `stores/user.ts` | `isStaff`, `producer` |
| `components/layout/AccountLink.vue` | The header's account link: Login, the dashboard, or the Desk |

Texts: `dashboard.*` in `i18n/locales/{ar,en}/dashboard.ts`.
