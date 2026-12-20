# Contracts with naqel

Ozone requires naqel (`required_apps` in `ozone/hooks.py`). It reads and changes naqel's records only through the
functions and hooks below, and never edits naqel's code. The producer dashboard's own rules are in
[../producer_dashboard/](../producer_dashboard/README.md).

## Functions

| naqel function or constant | Used by | For |
| --- | --- | --- |
| `naqel.utils.facility_rules.facility_rules` | `portal/facilities.py: get_facility_settings` | Whether the facility form requires the pin and the address document (Naqel Settings) |
| `naqel.utils.credentials`: `CREDENTIAL_FIELDS`, `CREDENTIAL_FLAGS`, `CREDENTIAL_TYPES`, `credential_flags` | `portal/facilities.py` | A facility's documents: their fields, and each document type's expiry and shared flags |
| `naqel.utils.location.map_location`: `resolve_map_location`, `_point` | `portal/facilities.py` | A pasted Google Maps value, or a dropped pin, made into coordinates |
| `naqel.utils.location.regions.policy`: `region_policy`, `pin_region` | `portal/facilities.py` | Whether a region is required, at which level, and the region a pin falls in |
| `naqel.utils.location.regions.lookup`: `address_of`, `region_path`, `region_titles` | `portal/facilities.py` | The region picker's labels and the address a region fills |
| `naqel.utils.location.regions.lookup.region_at_level` | `contract_print.py` | The contract's region at a given level |
| `naqel.utils.registration`: `registration_documents`, `facility_document`, `set_registration_document` | `portal/requests.py` | The document a service requires, kept on the facility |
| `naqel.utils.request_status`: the statuses, `EDITABLE`, `TRANSITIONS`, `change_status` | `portal/requests.py`, `portal/quotations.py` | Changing a request, answering a clarification and withdrawing it, by naqel's status rules (a request is Open once saved: CON-P014) |
| Service Request's `status_reason` (read only, filled by naqel) | `portal/requests.py` | Why a request was Withdrawn or Rejected (CON-Q089, task CON-S010) |
| `naqel.utils.service_term`: `has_end_date`, `DURATION_BASED` | `portal/requests.py`, `portal/quotations.py`, `portal/contracts.py`, `contract_print.py` | Whether a service has an end date, and its minimum period |
| `naqel...service_request.open_request` | `portal/requests.py` | One open request per facility and service |
| `naqel...waste_calculator`: `find_service_setup`, `get_allowed_facility_uoms`, `get_facility_uom_hierarchy`, `default_wastes_locked`, `parse_waste_items`, `WASTE_SEP`, `client_waste_report` | `portal/requests.py`, `portal/quotations.py` | A request's units and wastes; the waste report the client sees |
| `naqel...waste_type.get_wastes` | `portal/requests.py` | The wastes a waste type may add |
| `naqel...service_quotation`: `CLIENT_STATUSES`, `AWAITING_CLIENT`, `NEEDS_MESSAGE`, `ServiceQuotation` | `portal/quotations.py`, `portal/overview.py` | The client's answer to a quotation |
| `naqel.utils.contract.signature`: `can_sign`, `sign_contract` | `portal/contracts.py` | The client signing its contract |
| `naqel.utils.offer`: `CLIENT_STATUSES`, `AWAITING_CLIENT`, `NEEDS_MESSAGE`, `is_past_valid_till`; `ServiceContract.set_client_decision`; `renewal_of`, `valid_till`, `rejection_reason` | `portal/contracts.py` | The client answering a contract offered to it, and what its card shows (CON-S020) |
| `naqel.utils.contract.contract_status.AWAITING_PAYMENT` | `portal/contracts.py`, `notifications.py` | A contract issued and waiting for its required payment (CON-S019) |
| `naqel.utils.contract.payment`: `required_payment`, `received_payment`, `still_required` | `portal/contracts.py` | What a contract Awaiting Payment asks, has received and still asks (CON-S019) |
| `naqel.utils.contract.transfer`: `bank_details`, `transfer_under_review`, `report_transfer`, `REPORTED` | `portal/contracts.py`, `notifications.py` | Where to transfer, the reported transfer under review, the client's report, and the mark of a reported draft (CON-P009 rules 8–10) |
| `naqel.utils.contract.payment_request`: `can_give_checkout`, `contract_payment_url`, `PAYMENT_REQUEST` | `portal/contracts.py` | Whether a contract can be paid online now, and its Moyasar checkout (CON-P009 rule 11, task CON-S027) |

The dotted `naqel...` paths are the DocType modules under `naqel/naqel_contracting/doctype/`,
`naqel/naqel_calculator/doctype/` and `naqel/naqel/doctype/`.

## Hooks on naqel's DocTypes

| Hook (`ozone/hooks.py`) | DocType | Calls |
| --- | --- | --- |
| `has_website_permission` | Facility | `ozone.producer.facility_website_permission` |
| `doc_events` `on_update` | Service Quotation | `ozone.notifications.quotation_sent` |
| `doc_events` `on_update` | Service Request | `ozone.notifications.clarification_asked` |
| `doc_events` `on_update` | Service Contract | `ozone.notifications.contract_offered` |
| `doc_events` `on_submit` | Service Contract | `ozone.notifications.contract_issued` |
| `doc_events` `on_submit`, `on_trash` | Payment Entry (ERPNext's, referencing naqel's Service Contract) | `ozone.notifications.payment_received`, `ozone.notifications.transfer_refused` (naqel's `refuse_transfer` deletes the reported draft with `flags.refusal_reason`) |
| `moyasar_return_page` (the moyasar app's hook) | A paid checkout of a Payment Request against a Service Contract | `ozone.portal.contracts.return_page`: the Contracts page in the payer's language (task CON-S027) |

## Records

A producer's facility is naqel's Facility, saved through its controller: naqel's validation decides what is
refused, a repeated site included (naqel's CON-P012), and Ozone shows naqel's message.
