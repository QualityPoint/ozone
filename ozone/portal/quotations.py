"""The producer's quotations: what Ozone's team offers for one of its requests, and the producer's answer
(docs/producer_dashboard/api.md).

A Service Quotation is the team's until they send it (Open, or Revised when sent again); the producer sees
naqel's CLIENT_STATUSES. It shows the amount to pay, how each set of its containers (a waste
type's, or the whole facility's) is collected, the service period and the waste calculation report. It names
the container type only when the collection deploys one at the facility. The producer answers an Open or Revised
quotation (accepts it, asks for a revision, or rejects it) and reads its comments with the team, but doesn't write
there: the message an answer needs is the one comment it adds (questions go through the request's clarification)."""

import json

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
from naqel.utils.request_status import (
	EXPIRED,
	WITHDRAWN,
)
from naqel.utils.service_term import (
	has_end_date,
)

from ozone.portal import comments, own_doc, status_color
from ozone.producer import owned_names

# Final quotations: their request ended with them (Withdrawn or Expired) and stays on the Quotations page, where the
# producer answered it (CON-P005 rules 8, 10; CON-Q037; task CON-S008)
ENDED = ("Rejected", "Expired")
ENDED_REQUESTS = (WITHDRAWN, EXPIRED)


def awaits_answer(quotation) -> bool:
	"""A sent, unsubmitted quotation waits for the producer's answer: Open, or Revised after a revision request
	(naqel's AWAITING_CLIENT; CON-Q044), and within its Valid Till, past which naqel refuses an answer though its daily
	job may not have marked it Expired yet. Takes a document or a row with status and valid_till (tasks CON-S003,
	CON-S008)."""
	return quotation.status in AWAITING_CLIENT and not ServiceQuotation.is_past_valid_till(quotation)


def request_quotations(producer: frappe._dict, requests: list[str]) -> dict[str, list[dict]]:
	"""The quotations the producer answers, by request: {request: [{name, status, status_label, grand_total,
	currency, valid_till, can_decide, reason}]}, newest first; `reason` is a Rejected one's (rejection_reason). Not
	the submitted ones: those are on the Contracts page (portal/contracts.py)."""
	if not requests:
		return {}
	out: dict[str, list[dict]] = {}
	for row in frappe.get_all(
		"Service Quotation",
		filters={
			"name": ["in", owned_names("Service Quotation", producer) or [""]],
			"service_request": ["in", requests],
			"status": ["in", CLIENT_STATUSES],
			"docstatus": 0,
		},
		fields=[
			"name",
			"service_request",
			"status",
			"rounded_total",
			"grand_total",
			"currency",
			"valid_till",
		],
		order_by="creation desc",
	):
		out.setdefault(row.service_request, []).append(
			{
				"name": row.name,
				"status": row.status,
				"status_label": _(row.status),
				"status_color": status_color("Service Quotation", row.status),
				"grand_total": flt(row.rounded_total) or flt(row.grand_total),
				"currency": row.currency,
				"valid_till": row.valid_till,
				"can_decide": awaits_answer(row),
				"reason": rejection_reason(row.name) if row.status == "Rejected" else None,
			}
		)
	return out


def get_quotations(producer: frappe._dict) -> list[dict]:
	"""The producer's requests that have turned into a quotation, newest first: each with the quotations the
	team has sent for it (none yet while the team prepares it). A request that ended with its quotation (Withdrawn
	after a rejection, or Expired) stays listed, its last quotation Rejected or Expired (CON-Q037). A request whose
	quotation has been submitted has moved on to the Contracts page."""
	from ozone.portal.requests import QUOTED, get_service_requests

	submitted = set(
		frappe.get_all(
			"Service Quotation",
			filters={"name": ["in", owned_names("Service Quotation", producer) or [""]], "docstatus": 1},
			pluck="service_request",
		)
	)
	requests = get_service_requests(
		producer, {"status": ["in", (QUOTED, *ENDED_REQUESTS)]}, include_quoted=True
	)
	return [
		request
		for request in requests
		if request.name not in submitted
		and (request.status == QUOTED or (request.quotations and request.quotations[0]["status"] in ENDED))
	]


def rejection_reason(name: str) -> str | None:
	"""Why a Rejected quotation was rejected: the comment its rejection wrote (naqel's set_client_decision, or the
	note recorded on the client's behalf, answer_on_client_behalf), the first after the save that made it Rejected.
	Its message alone, without the status label or the client's letter (CON-P005 rule 10; CON-P001 rule 10)."""
	since = next(
		(
			version.creation
			for version in frappe.get_all(
				"Version",
				filters={"ref_doctype": "Service Quotation", "docname": name},
				fields=["creation", "data"],
				order_by="creation desc",
			)
			if ["status", "Rejected"]
			in [change[::2] for change in json.loads(version.data or "{}").get("changed", [])]
		),
		None,
	)
	if not since:
		return None
	content = frappe.db.get_value(
		"Comment",
		{
			"reference_doctype": "Service Quotation",
			"reference_name": name,
			"comment_type": "Comment",
			"creation": [">=", since],
		},
		"content",
		order_by="creation asc",
	)
	return comments.message(content) or None


def get_quotation(producer: frappe._dict, name: str) -> dict:
	quotation = _visible(name, producer)
	ends = has_end_date(quotation.service_term)
	return {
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
		# Why it was rejected, the producer's or recorded on its behalf (CON-P005 rule 10; task CON-S008)
		"reason": rejection_reason(quotation.name) if quotation.status == "Rejected" else None,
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
	return {
		"waste_type": _(row.waste_type or ""),
		"mechanism": _(mechanism.collection_mechanism_name or row.collection_mechanism or ""),
		"description": _(mechanism.description or ""),
		"count": cint(row.collection_count) or 1,
		"period_count": cint(row.collection_period_count) or 1,
		"period_uom": row.collection_period_uom or "Day",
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
