"""The producer's requests on the portal worked by naqel's statuses (tasks CON-S003, CON-S010; CON-P004 rules 2, 4, 5,
8, 12, 16; CON-T001): Send makes a Draft Open, never submitted; a Draft and a request in Require Clarification are
changed, the latter keeping its facility and service; the producer's answer makes it Clarified, a note optional; the
producer withdraws a request with a reason, never once a quotation or contract follows; the Requests page lists the
request's own endings with naqel's Status Reason, and leaves those that came through a quotation to the Quotations
page; the producer is alerted when asked to clarify. The requests are naqel's bare rows, so their value work is
patched, as naqel's own request tests do."""

from unittest.mock import patch

import frappe
from frappe.utils import nowdate
from naqel.naqel_contracting.doctype.service_request.service_request import ServiceRequest
from naqel.tests.crm import CUSTOMER, FACILITY, QUOTED_SERVICE, SERVICE_SETUP, quotation, request
from naqel.utils.request_status import REJECTED, REQUIRE_CLARIFICATION, change_status

from ozone.api import portal
from ozone.portal.requests import (
	clarify_request,
	get_request_options,
	get_service_request,
	get_service_requests,
	save_service_request,
	submit_service_request,
	withdraw_service_request,
)
from ozone.tests.utils import DESK_USER, PORTAL_USER, PortalTestCase

# Where the client may still withdraw it (naqel's TRANSITIONS; CON-P004 rules 5, 8)
BEFORE_AN_OFFER = ("Draft", "Open", "Require Clarification", "Clarified")


def status_of(name: str) -> tuple[str, int]:
	return tuple(frappe.db.get_value("Service Request", name, ["status", "docstatus"]))


def comments(name: str) -> list[frappe._dict]:
	return frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Service Request", "reference_name": name, "comment_type": "Comment"},
		fields=["content", "owner"],
	)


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

	def test_changed_while_draft_or_require_clarification(self):
		# CON-P004 rule 12: naqel's EDITABLE
		for status, editable in (
			("Draft", True),
			("Require Clarification", True),
			("Open", False),
			("Clarified", False),
			("Quotation", False),
			("Withdrawn", False),
		):
			name = request(status=status)
			self.as_portal_user()
			self.assertEqual(get_service_request(self.producer, name)["can_edit"], editable, status)
			if status != "Draft":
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

	def test_clarified_without_a_note(self):
		# CON-P004 rule 4: the note is optional, and none is written
		name = request(status="Require Clarification")
		self.as_portal_user()
		clarify_request(self.producer, name, "  ")
		self.assertEqual(status_of(name), ("Clarified", 0))
		self.assertEqual(comments(name), [])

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
		self.assertRaises(frappe.PermissionError, withdraw_service_request, stranger, name, "Not mine.")
		self.assertEqual(status_of(name), ("Draft", 0))


class TestChangeInClarification(PortalTestCase):
	"""A request in Require Clarification saved from the portal's form (CON-P004 rule 12): the facility is the
	producer's through its links, and the service's setup and waste types are patched, as the bare rows have none, and
	so is naqel's value work (set_values, check_values)."""

	def setUp(self):
		super().setUp()
		for method in ("set_values", "check_values"):
			patch.object(ServiceRequest, method).start()
		patch("ozone.portal.requests._service_setup", return_value=SERVICE_SETUP).start()
		patch("ozone.portal.requests._waste_types", return_value=[]).start()
		self.addCleanup(patch.stopall)
		request(status="Draft")  # the bare masters
		if not frappe.db.exists("Dynamic Link", {"parenttype": "Facility", "parent": FACILITY}):
			frappe.get_doc(
				{
					"doctype": "Dynamic Link",
					"parenttype": "Facility",
					"parentfield": "links",
					"parent": FACILITY,
					"link_doctype": "Customer",
					"link_name": CUSTOMER,
				}
			).db_insert()

	def save(self, name: str, **values) -> dict:
		return save_service_request(
			self.producer,
			{
				"name": name,
				"facility": FACILITY,
				"service_type": QUOTED_SERVICE,
				"start_date": nowdate(),
				**values,
			},
		)

	def test_saved_and_left_waiting_or_saved_and_clarified(self):
		waiting, clarified = request(status="Require Clarification"), request(status="Require Clarification")
		self.as_portal_user()
		self.save(waiting, facility_measurement=120)
		self.assertEqual(status_of(waiting), ("Require Clarification", 0))
		self.assertEqual(frappe.db.get_value("Service Request", waiting, "facility_measurement"), 120)
		self.save(clarified, facility_measurement=80, clarify=1)
		self.assertEqual(status_of(clarified), ("Clarified", 0))

	def test_facility_and_service_stay_as_sent(self):
		name = request(status="Require Clarification")
		frappe.db.set_value("Service Request", name, "service_type", "_Test CRM Direct Service")
		self.as_portal_user()
		self.assertRaisesRegex(frappe.ValidationError, "stays as sent", self.save, name)
		self.assertEqual(status_of(name), ("Require Clarification", 0))

	def test_a_sent_request_is_not_saved(self):
		name = request(status="Open")
		self.as_portal_user()
		self.assertRaisesRegex(frappe.ValidationError, "has been sent", self.save, name)


class TestWithdraw(PortalTestCase):
	def test_withdrawn_with_a_reason(self):
		# CON-P004 criterion 1 on the portal: the reason required, kept as a comment and as the Status Reason
		for status in BEFORE_AN_OFFER:
			name = request(status=status)
			self.as_portal_user()
			self.assertTrue(get_service_request(self.producer, name)["can_withdraw"], status)
			self.assertRaisesRegex(
				frappe.ValidationError, "Say why", withdraw_service_request, self.producer, name, " "
			)
			self.assertEqual(status_of(name), (status, 0))
			withdraw_service_request(self.producer, name, "We moved to another branch.")
			self.assertEqual(status_of(name), ("Withdrawn", 0))
			(comment,) = comments(name)
			self.assertIn("We moved to another branch.", comment.content)
			self.assertEqual(comment.owner, PORTAL_USER)
			listed = get_service_request(self.producer, name)
			self.assertEqual(listed["status_reason"], "We moved to another branch.")
			self.assertFalse(listed["can_withdraw"])
			self.assertFalse(listed["can_edit"])
			frappe.set_user("Administrator")

	def test_not_once_a_quotation_or_contract_follows(self):
		# CON-P004 criterion 5, the client's side
		for status in ("Quotation", "Contract", "Withdrawn", "Rejected", "Expired"):
			name = request(status=status)
			self.as_portal_user()
			self.assertFalse(get_service_request(self.producer, name)["can_withdraw"], status)
			self.assertRaises(
				frappe.ValidationError, withdraw_service_request, self.producer, name, "Too late."
			)
			self.assertEqual(status_of(name), (status, 0))
			frappe.set_user("Administrator")

	def test_the_endpoint_is_a_post(self):
		self.assertEqual(
			tuple(frappe.allowed_http_methods_for_whitelisted_func[portal.withdraw_service_request]),
			("POST",),
		)


class TestRequestEndings(PortalTestCase):
	def test_each_ending_listed_once_where_it_happened(self):
		# CON-P004 criterion 8 read with CON-Q091
		withdrawn, rejected, open_ = request(status="Open"), request(status="Open"), request(status="Open")
		through_quotation, expired = request(status="Withdrawn"), request(status="Expired")
		quotation(through_quotation, status="Rejected", docstatus=0, rejection_reason="Too costly.")
		quotation(expired, status="Expired", docstatus=0)
		frappe.set_user(DESK_USER)
		change_status(frappe.get_doc("Service Request", rejected), REJECTED, "Outside the areas we serve.")
		self.as_portal_user()
		withdraw_service_request(self.producer, withdrawn, "No longer needed.")

		listed = {row.name: row for row in get_service_requests(self.producer)}
		self.assertEqual(listed[withdrawn].status_reason, "No longer needed.")
		self.assertEqual(listed[rejected].status_reason, "Outside the areas we serve.")
		self.assertIsNone(listed[open_].status_reason)
		self.assertTrue(listed[open_].can_withdraw)
		# Ended through its quotation: on the Quotations page alone
		self.assertNotIn(through_quotation, listed)
		self.assertNotIn(expired, listed)
		# A facility's history keeps every request
		history = {row.name for row in get_service_requests(self.producer, include_quoted=True)}
		self.assertTrue({through_quotation, expired} <= history)

		statuses = [row["value"] for row in get_request_options(self.producer)["statuses"]]
		self.assertIn("Withdrawn", statuses)
		self.assertIn("Rejected", statuses)
		for status in ("Expired", "Quotation", "Contract"):
			self.assertNotIn(status, statuses)
