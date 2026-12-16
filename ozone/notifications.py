"""The producer's notifications in its dashboard (docs/producer_dashboard/notifications.md): Frappe's Notification Log of
type Alert, which is never e-mailed, for each website user of the party a record belongs to (producer.party_users), in
that user's language. Written by document hooks (hooks.py doc_events) when Ozone's team acts on the producer's records:

- a quotation sent to them (Open), or sent again revised (Revised), waiting for their answer;
- a Service Request they are asked to clarify;
- a contract issued (submitted).

No payment or renewal alert until the contract's own payment and renewal are built (CON-S024)."""

import frappe
from frappe import _

from ozone.producer import party_users

# The dashboard section each notified record opens in (the frontend's localized path)
SECTIONS = {
	"Service Quotation": "quotations",
	"Service Request": "requests",
	"Service Contract": "contracts",
}


def notify(party_type: str, party: str, doctype: str, name: str, message):
	"""An Alert for each of the party's website users; `message(lang)` is its text in that user's language."""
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
			}
		).insert(ignore_permissions=True)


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
	"""Service Contract on_submit: issued."""
	notify(
		"Customer",
		contract.customer,
		contract.doctype,
		contract.name,
		lambda lang: _("Contract {0} has been issued.", lang=lang).format(contract.name),
	)
