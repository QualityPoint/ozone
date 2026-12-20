"""The producer's contracts (docs/producer_dashboard/api.md): each quotation it accepted that the team has
submitted, and each request the team contracts straight away (its Service allows it), with the Service Contract that
follows it ("being prepared" until the team issues one), and any other contract of its Customer. A contract still in
Draft is the team's and isn't shown, nor is a cancelled one. A contract Awaiting Payment is paid by a bank transfer
the client reports (CON-P009 rules 8 to 10, task CON-S019), or online through a Moyasar checkout of a Payment Request
against it (rule 11, task CON-S027), and the payer comes back to the Contracts page (return_page)."""

import json

import frappe
from frappe import _
from frappe.utils import flt
from naqel.utils.contract.contract_status import AWAITING_PAYMENT
from naqel.utils.contract.payment import (
	received_payment,
	required_payment,
	still_required,
)
from naqel.utils.contract.payment_request import (
	PAYMENT_REQUEST,
	can_give_checkout,
	contract_payment_url,
)
from naqel.utils.contract.signature import (
	can_sign,
)
from naqel.utils.contract.signature import (
	sign_contract as sign_service_contract,
)
from naqel.utils.contract.transfer import (
	bank_details,
	transfer_under_review,
)
from naqel.utils.contract.transfer import (
	report_transfer as report_contract_transfer,
)
from naqel.utils.service_term import (
	has_end_date,
)

from ozone.locales import current_locale, localized_path
from ozone.portal import own_doc, status_color
from ozone.producer import owned_names

CONTRACT = "Service Contract"
# The dashboard's Contracts page (frontend/src/config/site.ts: dashboardPath and its "contracts" page)
CONTRACTS_PAGE = "/dashboard/contracts"
HIDDEN_STATUSES = ("Draft", "Cancelled")
# Paid, waiting for the producer's signature (naqel's contract_status.get_submitted_status)
UNSIGNED = "Unsigned"
CONTRACT_FIELDS = [
	"name",
	"docstatus",
	"status",
	"company",
	"customer",
	# What its payment helpers read (naqel.utils.contract.payment)
	"payment_requirement",
	"advance_payment_percentage",
	"advance_paid",
	"party_account_currency",
	"conversion_rate",
	"rounded_total",
	"grand_total",
	"contract_date",
	"start_date",
	"end_date",
	"service_term",
	"net_total",
	"currency",
	"document_type",
	"document_name",
	"is_signed",
	"signee",
	"signed_on",
	"letter_head",
]


def get_contracts(producer: frappe._dict) -> list[dict]:
	"""Newest first: `{quotation, service_title, facility, facility_title, amount, currency, start_date, end_date,
	contract}`, with no end date for a service without one. `quotation` is None for a contract that follows none of the producer's
	quotations, and `contract` None while the team prepares it."""
	quotations = frappe.get_all(
		"Service Quotation",
		filters={"name": ["in", owned_names("Service Quotation", producer) or [""]], "docstatus": 1},
		fields=[
			"name",
			"service_type",
			"facility",
			"rounded_total",
			"grand_total",
			"currency",
			"start_date",
			"end_date",
			"service_term",
		],
		order_by="modified desc",
	)
	names = [q.name for q in quotations] or [""]
	issued = issued_contracts("Service Quotation", names)
	entries = [
		_entry(
			quotation=q.name,
			service_type=q.service_type,
			facility=q.facility,
			amount=flt(q.rounded_total) or flt(q.grand_total),
			currency=q.currency,
			start_date=q.start_date,
			end_date=q.end_date,
			service_term=q.service_term,
			contract=issued.get(q.name),
		)
		for q in quotations
	]

	# The requests the team contracts straight away: listed from their contract's draft on
	direct = frappe.get_all(
		"Service Contract",
		filters={
			"document_type": "Service Request",
			"document_name": ["in", owned_names("Service Request", producer) or [""]],
			"docstatus": ["<", 2],
		},
		pluck="document_name",
	)
	requests = frappe.get_all(
		"Service Request",
		filters={"name": ["in", direct or [""]]},
		fields=["name", "service_type", "facility", "start_date", "end_date", "service_term"],
		order_by="modified desc",
	)
	contracted = issued_contracts("Service Request", [r.name for r in requests] or [""])
	for request in requests:
		contract = contracted.get(request.name)
		entries.append(
			_entry(
				quotation=None,
				service_type=request.service_type,
				facility=request.facility,
				amount=flt(contract.net_total) if contract else 0,
				currency=contract.currency if contract else None,
				start_date=request.start_date,
				end_date=request.end_date,
				service_term=request.service_term,
				contract=contract,
			)
		)
	listed = {("Service Quotation", name) for name in names} | {("Service Request", r.name) for r in requests}

	# The Customer's other contracts, made without one of these quotations or requests
	for contract in frappe.get_all(
		"Service Contract",
		filters={"name": ["in", owned_names("Service Contract", producer) or [""]], "docstatus": ["<", 2]},
		fields=CONTRACT_FIELDS,
		order_by="creation desc",
	):
		if not _shown(contract) or (contract.document_type, contract.document_name) in listed:
			continue  # listed with its quotation or request above
		entries.append(
			_entry(
				quotation=None,
				service_type=None,
				facility=None,
				amount=flt(contract.net_total),
				currency=contract.currency,
				start_date=contract.start_date,
				end_date=contract.end_date,
				service_term=contract.service_term,
				contract=contract,
			)
		)
	return entries


def _shown(contract) -> bool:
	"""Issued: not a Draft, nor Cancelled."""
	return contract.status not in HIDDEN_STATUSES


def issued_contracts(document_type: str, names: list[str]) -> dict:
	"""The contracts the producer sees (_shown) following these documents, by document: the Contracts page's, and
	what a request or quotation became on its own page (requests.py, quotations.py; CON-P021, task CON-S032)."""
	return {
		row.document_name: row
		for row in frappe.get_all(
			"Service Contract",
			filters={"document_type": document_type, "document_name": ["in", names], "docstatus": ["<", 2]},
			fields=CONTRACT_FIELDS,
			order_by="creation asc",  # the newest wins
		)
		if _shown(row)
	}


def _entry(
	*, quotation, service_type, facility, amount, currency, start_date, end_date, service_term, contract
):
	return {
		"quotation": quotation,
		"service_title": _(frappe.db.get_value("Waste Service", service_type, "service_name") or service_type)
		if service_type
		else "",
		# Empty for a contract that follows no quotation or request: under "All" facilities only
		"facility": facility or "",
		"facility_title": (frappe.db.get_value("Facility", facility, "facility_name") or facility)
		if facility
		else "",
		"amount": amount,
		"currency": currency,
		"start_date": start_date,
		"end_date": end_date if has_end_date(service_term) else None,
		"contract": contract and _contract(contract),
	}


def _contract(contract) -> dict:
	"""A contract as the producer sees it. One waiting for the producer's signature can be signed (can_sign); a signed
	one says by whom and when. `payment` while it is Awaiting Payment (_payment); `payment_received` once what its
	Service requires is paid and only the signature is missing (Mockup 11 Board 3)."""
	return {
		"name": contract.name,
		"status": contract.status,
		"status_label": _(contract.status),
		"status_color": status_color("Service Contract", contract.status),
		"contract_date": contract.contract_date,
		"can_sign": can_sign(contract),
		"signed": bool(contract.is_signed) and {"signee": contract.signee, "signed_on": contract.signed_on},
		"payment": _payment(contract) if contract.status == AWAITING_PAYMENT else None,
		"payment_received": contract.status == UNSIGNED and required_payment(contract) > 0,
	}


def _payment(contract) -> dict:
	"""What the contract Awaiting Payment asks (Mockup 11 Boards 1 to 3): `{required, received, to_pay, currency,
	bank, under_review, refused, can_pay_online}`. `bank` is where to transfer (None: no transfer offered, rule 9);
	`under_review` the reported transfer Accounts checks (rule 8), else `refused` the last one refused with its reason
	(rule 10). Only while Awaiting Payment: Pay Online pays the advance alone (CON-Q112)."""
	review = transfer_under_review(contract.name)
	return {
		"can_pay_online": _can_pay_online(contract.name, review),
		"required": required_payment(contract),
		"received": received_payment(contract),
		"to_pay": still_required(contract),
		"currency": contract.currency,
		"bank": bank_details(contract),
		"under_review": review
		and {
			"number": review.reference_no,
			"date": review.reference_date,
			"amount": review.paid_amount,
			"currency": review.currency,
		},
		"refused": None if review else last_refusal(contract.name),
	}


def _can_pay_online(contract_name: str, review=None) -> bool:
	"""Pay Online is offered while no reported transfer is under review, one payment at a time (CON-Q113), and when
	naqel can give the contract a checkout (can_give_checkout: its company takes payments online, and no request part
	paid at the desk stands in the way, CON-Q114)."""
	return not review and can_give_checkout(contract_name)


def pay_online(producer: frappe._dict, name: str) -> dict:
	"""The Moyasar checkout of the producer's own contract Awaiting Payment (CON-P009 rule 11, task CON-S027):
	`{url}`, naqel's contract_payment_url, a Payment Request against it submitted without an email. Refused unless
	Pay Online is offered (_can_pay_online)."""
	contract = _own_contract(producer, name)
	if contract.status != AWAITING_PAYMENT or not _can_pay_online(
		contract.name, transfer_under_review(contract.name)
	):
		frappe.throw(_("This contract can't be paid online now."), title=_("Not Available"))
	url = contract_payment_url(contract.name)
	# A gateway giving no checkout is misconfigured: refused, so the request rolls back with it
	if not url:
		frappe.throw(_("This contract can't be paid online now."), title=_("Not Available"))
	return {"url": url}


def return_page(reference_doctype: str, reference_name: str) -> str | None:
	"""Moyasar's `moyasar_return_page` hook (task CON-S027, CON-Q115): the payer of a contract's Payment Request goes
	back to the Contracts page, in this request's language; anything else isn't Ozone's (None)."""
	if reference_doctype != PAYMENT_REQUEST:
		return None
	if frappe.db.get_value(PAYMENT_REQUEST, reference_name, "reference_doctype") != CONTRACT:
		return None
	return localized_path(CONTRACTS_PAGE, current_locale())


def last_refusal(contract_name: str) -> dict | None:
	"""The contract's last refused transfer (`{number, date, amount, currency, reason}`): the reason as Accounts wrote
	it, kept by the Alert that told the client (ozone.notifications.transfer_refused), and the transfer as it was,
	from Frappe's Deleted Document of its draft (`delete_doc: add_to_deleted_document`)."""
	alert = frappe.get_all(
		"Notification Log",
		filters={
			"document_type": "Service Contract",
			"document_name": contract_name,
			"source_doctype": "Payment Entry",
		},
		fields=["email_content", "source_name", "creation"],
		order_by="creation desc",
		limit=1,
	)
	if not alert:
		return None
	alert = alert[0]
	# Written just after the Alert (on_trash) in the same request; a later draft may reuse the name
	deleted = frappe.get_all(
		"Deleted Document",
		filters={
			"deleted_doctype": "Payment Entry",
			"deleted_name": alert.source_name,
			"creation": [">=", alert.creation],
		},
		pluck="data",
		order_by="creation asc",
		limit=1,
	)
	draft = frappe._dict(json.loads(deleted[0])) if deleted else frappe._dict()
	return {
		"number": draft.reference_no,
		"date": draft.reference_date,
		"amount": draft.paid_amount,
		"currency": draft.paid_from_account_currency,
		"reason": alert.email_content,
	}


def report_transfer(
	producer: frappe._dict, name: str, number: str, date: str, amount: float, file_url: str
) -> list[dict]:
	"""The producer reports its bank transfer for its own contract (naqel's utils.contract.transfer, rule 8):
	`get_contracts` again."""
	contract = _own_contract(producer, name)
	report_contract_transfer(contract.name, number, date, amount, file_url)
	return get_contracts(producer)


def _own_contract(producer: frappe._dict, name: str):
	"""One of the producer's contracts that it sees (_shown): issued."""
	contract = own_doc("Service Contract", name, producer)
	if not _shown(contract):
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	return contract


def get_contract_print(producer: frappe._dict, name: str) -> dict:
	"""The contract as it prints (`{html}`): its default print format under its letter head, so the producer reads
	what it signs."""
	return {"html": _print(_own_contract(producer, name))}


def _print(contract) -> str:
	"""The contract printed with the DocType's default print format under its own letter head, as the system: a
	producer has no permission to print it."""
	print_format = frappe.get_meta("Service Contract").default_print_format or "Standard"
	user = frappe.session.user
	frappe.set_user("Administrator")
	try:
		return frappe.get_print(
			"Service Contract",
			contract.name,
			print_format,
			doc=contract,
			letterhead=contract.letter_head,
		)
	finally:
		frappe.set_user(user)


def sign_contract(producer: frappe._dict, name: str, signee: str, signature: str) -> list[dict]:
	"""The producer signs its issued contract (naqel's utils.contract.signature): `get_contracts` again."""
	contract = _own_contract(producer, name)
	sign_service_contract(contract.name, signee, signature)
	return get_contracts(producer)
