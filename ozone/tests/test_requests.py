"""The producer's requests on the portal worked by naqel's statuses (task CON-S003; CON-P004 rules 2, 4, 12;
CON-T001): Send makes a Draft Open, never submitted; the producer's answer makes it Clarified; only a Draft is
changed; the producer is alerted when asked to clarify. The requests are naqel's bare rows, so their value work is
patched, as naqel's own request tests do."""

from unittest.mock import patch

import frappe
from naqel.naqel_contracting.doctype.service_request.service_request import ServiceRequest
from naqel.tests.crm import request
from naqel.utils.request_status import REQUIRE_CLARIFICATION, change_status

from ozone.portal.requests import clarify_request, get_service_request, submit_service_request
from ozone.tests.utils import DESK_USER, PORTAL_USER, PortalTestCase


def status_of(name: str) -> tuple[str, int]:
	return tuple(frappe.db.get_value("Service Request", name, ["status", "docstatus"]))


class TestRequests(PortalTestCase):
	def setUp(self):
		super().setUp()
		for method in ("set_values", "check_values"):
			patcher = patch.object(ServiceRequest, method)
			setattr(self, method, patcher.start())
			self.addCleanup(patcher.stop)

	def test_send_makes_a_draft_open_never_submitted(self):
		name = request(status="Draft")
		self.as_portal_user()
		self.assertTrue(get_service_request(self.producer, name)["can_edit"])
		submit_service_request(self.producer, name)
		self.assertEqual(status_of(name), ("Open", 0))
		# Sending checks the values again (naqel's request_status.checks_values)
		self.set_values.assert_called_once()

	def test_only_a_draft_is_changed(self):
		for status in ("Open", "Require Clarification", "Clarified", "Quotation"):
			name = request(status=status)
			self.as_portal_user()
			self.assertFalse(get_service_request(self.producer, name)["can_edit"])
			self.assertRaisesRegex(
				frappe.ValidationError, "has been sent", submit_service_request, self.producer, name
			)
			self.assertEqual(status_of(name), (status, 0))

	def test_an_answer_makes_it_clarified(self):
		name = request(status="Require Clarification")
		self.as_portal_user()
		self.assertTrue(get_service_request(self.producer, name)["can_reply"])
		answer = clarify_request(self.producer, name, "The site has two gates.")
		self.assertEqual(status_of(name), ("Clarified", 0))
		self.assertFalse(answer["can_reply"])
		self.assertIn("The site has two gates.", [comment["text"] for comment in answer["comments"]])

	def test_answers_only_when_asked(self):
		name = request(status="Open")
		self.as_portal_user()
		self.assertRaises(frappe.ValidationError, clarify_request, self.producer, name, "Hello.")
		self.assertEqual(status_of(name), ("Open", 0))

	def test_producer_is_alerted_when_asked_to_clarify(self):
		name = request(status="Open")
		frappe.set_user(DESK_USER)
		change_status(frappe.get_doc("Service Request", name), REQUIRE_CLARIFICATION, "How big is the site?")
		self.assertTrue(
			frappe.db.exists(
				"Notification Log",
				{"for_user": PORTAL_USER, "document_type": "Service Request", "document_name": name},
			)
		)

	def test_another_producers_request_is_not_permitted(self):
		name = request(status="Draft")
		self.as_portal_user()
		stranger = frappe._dict(self.producer, parties=[("Customer", "_Test Customer 2")])
		self.assertRaises(frappe.PermissionError, submit_service_request, stranger, name)
		self.assertEqual(status_of(name), ("Draft", 0))
