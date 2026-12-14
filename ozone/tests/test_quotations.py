"""The producer's answer to a quotation on the portal (task CON-S003; CON-P005 rules 2, 5, criteria 3, 4): an Open or
a Revised quotation is accepted or rejected, a rejection with its reason, which naqel writes as the one comment and
which Withdraws the request; past its Valid Till it can't be answered. The quotations are naqel's bare rows, so their
priced save is replaced by what it does next (on_update, which moves the request), as naqel's own tests do."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, nowdate
from naqel.naqel_contracting.doctype.service_quotation import service_quotation
from naqel.naqel_contracting.doctype.service_quotation.service_quotation import ServiceQuotation
from naqel.tests.crm import quotation, request

from ozone.portal.quotations import decide_quotation, get_quotation
from ozone.tests.utils import PORTAL_USER, PortalTestCase

AWAITING = ("Open", "Revised")


def saved(doc, *args, **kwargs):
	"""The save once the status is set: written, then on_update moves the request (sync_request_status)."""
	frappe.db.set_value(doc.doctype, doc.name, "status", doc.status)
	doc.on_update()


def comments(name: str) -> list[frappe._dict]:
	return frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Service Quotation", "reference_name": name, "comment_type": "Comment"},
		fields=["content", "owner"],
	)


class TestQuotationAnswers(PortalTestCase):
	def setUp(self):
		super().setUp()
		patch.object(ServiceQuotation, "save", autospec=True, side_effect=saved).start()
		patch.object(service_quotation, "check_registration_document").start()
		self.addCleanup(patch.stopall)

	def quotation(self, status: str, valid_till: str | None = None) -> tuple[str, str]:
		"""A sent quotation and its request, a Quotation as once the quotation follows it."""
		service_request = request(status="Quotation")
		name = quotation(
			service_request,
			status=status,
			docstatus=0,
			transaction_date=add_days(nowdate(), -10),
			valid_till=valid_till or add_days(nowdate(), 1),
		)
		return name, service_request

	def test_open_and_revised_are_accepted(self):
		for status in AWAITING:
			name, service_request = self.quotation(status)
			self.as_portal_user()
			self.assertTrue(get_quotation(self.producer, name)["can_decide"])
			answer = decide_quotation(self.producer, name, "Accepted", "typed, not sent")
			self.assertEqual(answer["status"], "Accepted")
			self.assertFalse(answer["can_decide"])
			# An acceptance carries no comment, and the request goes on to its contract
			self.assertEqual(comments(name), [])
			self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Quotation")
			frappe.set_user("Administrator")

	def test_open_and_revised_are_rejected_with_the_reason(self):
		for status in AWAITING:
			name, service_request = self.quotation(status)
			self.as_portal_user()
			answer = decide_quotation(self.producer, name, "Rejected", "  The price is above our budget.  ")
			self.assertEqual(answer["status"], "Rejected")
			# naqel writes the reason as the one comment, under the client
			(comment,) = comments(name)
			self.assertIn("The price is above our budget.", comment.content)
			self.assertEqual(comment.owner, PORTAL_USER)
			self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Withdrawn")
			frappe.set_user("Administrator")

	def test_a_rejection_needs_a_reason(self):
		name, service_request = self.quotation("Open")
		self.as_portal_user()
		for reason in (None, "   "):
			self.assertRaisesRegex(
				frappe.ValidationError, "Say why", decide_quotation, self.producer, name, "Rejected", reason
			)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")
		self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Quotation")
		self.assertEqual(comments(name), [])

	def test_past_its_valid_till_it_is_not_answered(self):
		name, _request = self.quotation("Open", valid_till=add_days(nowdate(), -1))
		self.as_portal_user()
		self.assertFalse(get_quotation(self.producer, name)["can_decide"])
		self.assertRaisesRegex(
			frappe.ValidationError, "expired", decide_quotation, self.producer, name, "Accepted"
		)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")

	def test_only_accept_or_reject(self):
		# Asking for a revision comes with CON-S008
		name, _request = self.quotation("Open")
		self.as_portal_user()
		self.assertRaises(
			frappe.ValidationError, decide_quotation, self.producer, name, "Revision Requested", "x"
		)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")
