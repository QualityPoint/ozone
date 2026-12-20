"""The producer's quotations: what Ozone's team offers for one of its requests, and the producer's answer
(docs/producer_dashboard/api.md).

A Service Quotation is the team's until they send it (Open, or Revised when sent again); the producer sees
naqel's CLIENT_STATUSES. It shows the amount to pay, how each set of its containers (a waste
type's, or the whole facility's) is collected, the service period and the waste calculation report. It names
the container type only when the collection deploys one at the facility. The producer answers an Open or Revised
quotation (accepts it, asks for a revision, or rejects it) and reads its comments with the team, but doesn't write
there: the message an answer needs is the one comment it adds (questions go through the request's clarification)."""

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt
from naqel.naqel_calculator.doctype.waste_calculator.waste_calculator import (
	client_waste_report,
)
from naqel.naqel_contracting.doctype.service_quotation.service_quotation import (
	AWAITING_CLIENT,
	CLIENT_STATUSES,
	NEEDS_MESSAGE,
	ServiceQuotation,
)
from naqel.utils.collection_frequency import frequency_values
from naqel.utils.request_status import (
	EXPIRED,
	WITHDRAWN,
)
from naqel.utils.service_term import (
	has_end_date,
)

from ozone.portal import comments, own_doc, status_color
from ozone.portal.contracts import issued_contracts
from ozone.producer import owned_names

# Final quotations: their request ended with them (Withdrawn or Expired) and stays on the Quotations page, where the
# producer answered it (CON-P005 rules 8, 10; CON-Q037; task CON-S008), and on the Requests page (CON-Q127)
ENDED = ("Rejected", "Expired")
ENDED_REQUESTS = (WITHDRAWN, EXPIRED)


def awaits_answer(quotation) -> bool:
	"""A sent, unsubmitted quotation waits for the producer's answer: Open, or Revised after a revision request
	(naqel's AWAITING_CLIENT; CON-Q044), and within its Valid Till, past which naqel refuses an answer though its daily
	job may not have marked it Expired yet. Takes a document or a row with status and valid_till (tasks CON-S003,
	CON-S008)."""
	return quotation.status in AWAITING_CLIENT and not ServiceQuotation.is_past_valid_till(quotation)


def ended_with_quotation(request) -> bool:
	"""A request (as get_service_requests lists it, with its quotations newest first) that ended with its quotation:
	Withdrawn after the producer rejected it, or Expired, its last quotation Rejected or Expired. It is read only on
	the Requests page and opens its quotation, as one a quotation or contract followed (CON-Q127, task CON-S032)."""
	return (
		request.status in ENDED_REQUESTS
		and bool(request.quotations)
		and request.quotations[0]["status"] in ENDED
	)


def request_quotations(producer: frappe._dict, requests: list[str]) -> dict[str, list[dict]]:
	"""The quotations the team has sent the producer, by request: {request: [{name, status, status_label, grand_total,
	currency, valid_till, can_decide, reason, read_only, contract, contract_date, preparing}]}, newest first; `reason`
	is a Rejected one's, naqel's Rejection Reason (task CON-S012). A submitted one stays, read only (CON-P021 rule 3,
	task CON-S032): `contract` is the contract it became, else `preparing` while Ozone's team makes it (CON-Q131)."""
	if not requests:
		return {}
	rows = frappe.get_all(
		"Service Quotation",
		filters={
			"name": ["in", owned_names("Service Quotation", producer) or [""]],
			"service_request": ["in", requests],
			"status": ["in", CLIENT_STATUSES],
			"docstatus": ["<", 2],
		},
		fields=[
			"name",
			"docstatus",
			"service_request",
			"status",
			"rounded_total",
			"grand_total",
			"currency",
			"valid_till",
			"transaction_date",
			"rejection_reason",
		],
		order_by="creation desc",
	)
	contracts = issued_contracts(
		"Service Quotation", [row.name for row in rows if row.docstatus == 1] or [""]
	)
	out: dict[str, list[dict]] = {}
	for row in rows:
		contract = contracts.get(row.name)
		out.setdefault(row.service_request, []).append(
			{
				"name": row.name,
				"status": row.status,
				"status_label": _(row.status),
				"status_color": status_color("Service Quotation", row.status),
				"grand_total": flt(row.rounded_total) or flt(row.grand_total),
				"currency": row.currency,
				"valid_till": row.valid_till,
				"transaction_date": row.transaction_date,
				"can_decide": row.docstatus == 0 and awaits_answer(row),
				"reason": (row.rejection_reason or None) if row.status == "Rejected" else None,
				"read_only": row.docstatus == 1,
				"contract": contract.name if contract else None,
				"contract_date": contract.contract_date if contract else None,
				"preparing": row.docstatus == 1 and not contract,
			}
		)
	return out


def get_quotations(producer: frappe._dict) -> list[dict]:
	"""The producer's requests that have turned into a quotation, newest first: each with the quotations the
	team has sent for it (none yet while the team prepares it). Whatever became of it, a quotation stays (CON-P021
	rules 1, 3; task CON-S032): one its contract follows, read only, as one that ended with its request (Withdrawn after
	a rejection, or Expired; CON-Q037)."""
	from ozone.portal.requests import QUOTED, get_service_requests

	return [
		request
		for request in get_service_requests(producer)
		if request.status == QUOTED or request.quotations
	]


def get_quotation(producer: frappe._dict, name: str) -> dict:
	quotation = _visible(name, producer)
	ends = has_end_date(quotation.service_term)
	# Submitted: read only, with the contract it became, or being prepared (CON-P021 rule 3, task CON-S032)
	contract = (
		issued_contracts("Service Quotation", [quotation.name]).get(quotation.name)
		if quotation.docstatus == 1
		else None
	)
	return {
		"read_only": quotation.docstatus == 1,
		"contract": contract.name if contract else None,
		"contract_date": contract.contract_date if contract else None,
		"preparing": quotation.docstatus == 1 and not contract,
		"name": quotation.name,
		"status": quotation.status,
		"status_label": _(quotation.status),
		"status_color": status_color("Service Quotation", quotation.status),
		"service_request": quotation.service_request,
		"service_title": _(
			frappe.db.get_value("Waste Service", quotation.service_type, "service_name")
			or quotation.service_type
		),
		"facility_title": frappe.db.get_value("Facility", quotation.facility, "facility_name")
		or quotation.facility,
		"transaction_date": quotation.transaction_date,
		"valid_till": quotation.valid_till,
		"period": {
			"start_date": quotation.start_date,
			"end_date": quotation.end_date if ends else None,
			"duration": flt(quotation.service_duration) if ends else None,
			"duration_uom": quotation.duration_uom if ends else None,
		},
		"collections": [_collection(row) for row in quotation.collections],
		"amounts": {
			"currency": quotation.currency,
			# The total before the Additional Discount; the discount is the part taken off it (on the Grand Total, the
			# net total's share: the taxes follow), so total - discount + taxes = the grand total
			"net_total": flt(quotation.total),
			"taxes": [
				{"description": _(row.description or row.account_head or ""), "amount": flt(row.tax_amount)}
				for row in quotation.taxes
				if flt(row.tax_amount)
			],
			"discount": flt(quotation.total) - flt(quotation.net_total),
			"grand_total": flt(quotation.grand_total),
			"rounded_total": flt(quotation.rounded_total) or flt(quotation.grand_total),
			"in_words": quotation.in_words,
		},
		"report": _report(quotation),
		"can_decide": quotation.docstatus == 0 and awaits_answer(quotation),
		"can_reply": False,
		# Why it was rejected, the producer's or recorded on its behalf: naqel's Rejection Reason (CON-P005 rule 10;
		# tasks CON-S008, CON-S012)
		"reason": (quotation.rejection_reason or None) if quotation.status == "Rejected" else None,
		"comments": comments.thread(quotation),
	}


def decide_quotation(producer: frappe._dict, name: str, decision: str, comment: str | None = None) -> dict:
	"""Answer an Open or Revised quotation: accept it, ask for a revision or reject it (CON-P005 rules 2, 5; tasks
	CON-S003, CON-S008). naqel's set_client_decision validates the answer, writes its message as the one comment, and
	Withdraws the request on a rejection."""
	quotation = _visible(name, producer)
	message = cstr(comment).strip() if decision in NEEDS_MESSAGE else None
	if message and len(message) > comments.LIMIT:
		frappe.throw(_("Keep your answer under {0} characters.").format(comments.LIMIT))
	quotation.set_client_decision(decision, message)
	return get_quotation(producer, name)


def get_quotation_thread(producer: frappe._dict, name: str) -> dict:
	"""What the conversation refreshes: the comments, and the status (an answer given, or the quotation
	sent again, changes what the panel shows)."""
	quotation = _visible(name, producer)
	return {
		"status": quotation.status,
		"can_reply": False,
		"comments": comments.thread(quotation),
	}


def _collection(row) -> dict:
	"""How one of the quotation's sets is collected (naqel's Service Quotation Collection: a waste type's
	containers, or the whole facility's): its waste type, mechanism and frequency, and the container the
	collection deploys at the facility (its type and count), only when it deploys one."""
	mechanism = (
		frappe.get_cached_value(
			"Collection Mechanism",
			row.collection_mechanism,
			["collection_mechanism_name", "description"],
			as_dict=True,
		)
		if row.collection_mechanism
		else None
	) or frappe._dict()
	deploys = cint(row.requires_container_deployment) and row.collection_container_type
	frequency = frequency_values(row.collection_frequency)
	return {
		"waste_type": _(row.waste_type or ""),
		"mechanism": _(mechanism.collection_mechanism_name or row.collection_mechanism or ""),
		"description": _(mechanism.description or ""),
		"count": cint(frequency.collection_count) or 1,
		"period_count": cint(frequency.collection_period_count) or 1,
		"period_uom": frequency.collection_period_uom or "Day",
		"container": {
			"container_type": _(row.collection_container_type),
			"count": cint(row.collection_container_count),
			"image": frappe.get_cached_value("Container Type", row.collection_container_type, "image"),
		}
		if deploys
		else None,
	}


def _report(quotation) -> str:
	"""The waste calculation report, in the producer's language (naqel renders it when read). A calculation
	that no longer runs (its Service Setup disabled since) leaves the quotation without it, not unreadable."""
	try:
		return client_waste_report(quotation)
	except frappe.ValidationError:
		frappe.clear_messages()
		return ""


def _visible(name: str, producer: frappe._dict):
	"""One of the producer's quotations that the team has sent it, or PermissionError (as for another
	producer's: nothing reveals that a draft exists)."""
	quotation = own_doc("Service Quotation", name, producer)
	if quotation.status not in CLIENT_STATUSES:
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	return quotation
