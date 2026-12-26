"""The producer's notifications in its dashboard (docs/producer_dashboard/notifications.md): Frappe's Notification Log of
type Alert, which is never e-mailed, for each website user of the party a record belongs to (producer.party_users), in
that user's language. Written by document hooks (hooks.py doc_events) when Ozone's team acts on the producer's records:

- a quotation sent to them (Open), or sent again revised (Revised), waiting for their answer;
- a Service Request they are asked to clarify;
- a contract offered to them (Open), or offered again revised (Revised), waiting for their answer (task CON-S020);
- a contract issued (submitted), asking for its payment when it is Awaiting Payment;
- a payment received against a contract (its Payment Entry submitted);
- a bank transfer they reported, refused by Accounts with a reason (task CON-S019).

A renewal is a contract like another: it has no alert of its own (CON-P023)."""

import frappe
from frappe import _
from frappe.utils import flt
from naqel.utils.contract.contract_status import AWAITING_PAYMENT
from naqel.utils.contract.listed_payments import paid_contract
from naqel.utils.contract.transfer import REPORTED

from ozone.producer import party_users

CONTRACT = "Service Contract"

# The dashboard section each notified record opens in (the frontend's localized path)
SECTIONS = {
	"Service Quotation": "quotations",
	"Service Request": "requests",
	"Service Contract": "contracts",
}


def notify(party_type: str, party: str, doctype: str, name: str, message, **fields):
	"""An Alert for each of the party's website users; `message(lang)` is its text in that user's language. `fields`
	are more of the Notification Log's (a source, a text kept with it)."""
	default = frappe.db.get_default("lang") or "en"
	for user in party_users(party_type, party):
		lang = frappe.db.get_value("User", user, "language") or default
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"type": "Alert",
				"for_user": user,
				"from_user": frappe.session.user,
				"subject": message(lang),
				"document_type": doctype,
				"document_name": name,
				"link": SECTIONS[doctype],
				**fields,
			}
		).insert(ignore_permissions=True)


def _money(amount: float, currency: str | None) -> str:
	return frappe.format(flt(amount), {"fieldtype": "Currency", "options": currency})


def _became(doc, field: str, value: str) -> bool:
	"""The document's field became `value` on this save."""
	before = doc.get_doc_before_save()
	return doc.get(field) == value and (not before or before.get(field) != value)


def quotation_sent(quotation, method=None):
	"""Service Quotation on_update: sent to the client (Open), or sent again revised after their revision request
	(Revised, task CON-S008), waiting for their answer."""

	def sent(lang: str) -> str:
		return _("Quotation {0} is ready for your answer.", lang=lang).format(quotation.name)

	def revised(lang: str) -> str:
		return _("Quotation {0} was revised and is ready for your answer.", lang=lang).format(quotation.name)

	for status, message in (("Open", sent), ("Revised", revised)):
		if _became(quotation, "status", status):
			notify(quotation.quotation_to, quotation.party_name, quotation.doctype, quotation.name, message)


def contract_offered(contract, method=None):
	"""Service Contract on_update: offered to the client (Open), or offered again revised after their revision
	request (Revised), waiting for their answer (CON-P016 rule 1, task CON-S020; Mockup 13 Board 4)."""

	def offered(lang: str) -> str:
		return _("Contract {0} is ready for your answer.", lang=lang).format(contract.name)

	def revised(lang: str) -> str:
		return _("Contract {0} was revised and is ready for your answer.", lang=lang).format(contract.name)

	for status, message in (("Open", offered), ("Revised", revised)):
		if contract.docstatus == 0 and _became(contract, "status", status):
			notify("Customer", contract.customer, contract.doctype, contract.name, message)


def clarification_asked(request, method=None):
	"""Service Request on_update: Ozone's team asks the client to clarify it."""
	if _became(request, "status", "Require Clarification"):
		notify(
			request.request_from,
			request.party,
			request.doctype,
			request.name,
			lambda lang: _("Ozone's team asks you to clarify request {0}.", lang=lang).format(request.name),
		)


def contract_issued(contract, method=None):
	"""Service Contract on_submit: issued; one Awaiting Payment asks to be paid (Mockup 11 Board 4)."""

	def issued(lang: str) -> str:
		if contract.status == AWAITING_PAYMENT:
			return _("Contract {0} is issued: pay to have it take effect.", lang=lang).format(contract.name)
		return _("Contract {0} has been issued.", lang=lang).format(contract.name)

	notify("Customer", contract.customer, contract.doctype, contract.name, issued)


def payment_received(entry, method=None):
	"""Payment Entry on_submit: a payment received for a contract (Mockup 11 Board 4), found in the contract's own
	Payments table: the payment never names it (naqel's paid_contract, CON-T003; task CON-S067)."""
	paid = paid_contract(entry)
	if not paid:
		return

	def received(lang: str) -> str:
		return _("{0} received for contract {1}. Thank you.", lang=lang).format(
			_money(paid.amount, paid.currency), paid.contract
		)

	customer = frappe.db.get_value(CONTRACT, paid.contract, "customer")
	notify("Customer", customer, CONTRACT, paid.contract, received)


def transfer_refused(entry, method=None):
	"""Payment Entry on_trash: Accounts refused a bank transfer the client reported (naqel's refuse_transfer passes
	its reason in `flags.refusal_reason`; rule 10, Mockup 11 Board 4). The Alert's source is the deleted draft and
	it keeps the reason as written, which the contract's panel shows (ozone.portal.contracts.last_refusal)."""
	reason = entry.flags.get("refusal_reason")
	if entry.docstatus != 0 or not entry.get(REPORTED) or not reason:
		return
	# naqel's own on_trash took the draft off the contract just before: paid_contract still names it
	paid = paid_contract(entry)
	if not paid:
		return

	def refused(lang: str) -> str:
		return _("Your bank transfer for contract {0} was refused: {1}", lang=lang).format(
			paid.contract, reason
		)

	notify(
		"Customer",
		frappe.db.get_value(CONTRACT, paid.contract, "customer"),
		CONTRACT,
		paid.contract,
		refused,
		source_doctype=entry.doctype,
		source_name=entry.name,
		email_content=reason,
	)
