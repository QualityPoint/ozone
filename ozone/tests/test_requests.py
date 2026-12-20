"""The producer's requests on the portal worked by naqel's statuses (tasks CON-S003, CON-S010, CON-S037; CON-P004 rules
4, 5, 8, 16; CON-P014 rules 1-3, 5, 6; CON-T001): a request is Open once saved, never submitted, with no Draft and no
Send; it is changed while Open, Require Clarification or Clarified, keeping its facility and service as first saved;
the producer's answer makes it Clarified, a note optional; the
producer withdraws a request with a reason, never once a quotation or contract follows; the Requests page lists every
request with naqel's Status Reason, one that moved on read only and opening what it became (CON-P021, task CON-S032);
the producer is alerted when asked to clarify. The requests are naqel's bare rows, so their value work is
patched, as naqel's own request tests do."""

from unittest.mock import patch

import frappe
from frappe.utils import nowdate
from naqel.naqel_contracting.doctype.service_request.service_request import ServiceRequest
from naqel.tests.contracts import contract
from naqel.tests.crm import (
	CUSTOMER,
	FACILITY,
	FACILITY_UOM,
	QUOTED_SERVICE,
	SERVICE_SETUP,
	quotation,
	request,
)
from naqel.utils.request_status import REJECTED, REQUIRE_CLARIFICATION, change_status

from ozone.api import portal
from ozone.portal.requests import (
	clarify_request,
	get_request_options,
	get_service_request,
	get_service_requests,
	save_service_request,
	withdraw_service_request,
)
from ozone.tests.utils import DESK_USER, PORTAL_USER, PortalTestCase

# Where the client may still change and withdraw it (naqel's EDITABLE and TRANSITIONS; CON-P004 rules 5, 8, CON-P014
# rule 5)
BEFORE_AN_OFFER = ("Open", "Require Clarification", "Clarified")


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

	def test_changed_while_open_require_clarification_or_clarified(self):
		# CON-P014 rule 5: naqel's EDITABLE, until a quotation or contract follows or it ends
		for status, editable in (
			("Open", True),
			("Require Clarification", True),
			("Clarified", True),
			("Quotation", False),
			("Withdrawn", False),
		):
			name = request(status=status)
			self.as_portal_user()
			self.assertEqual(get_service_request(self.producer, name)["can_edit"], editable, status)

	def test_no_send_on_the_portal(self):
		# CON-P014 rule 1: the endpoint is gone with Draft
		self.assertFalse(hasattr(portal, "submit_service_request"))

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
		name = request(status="Open")
		self.as_portal_user()
		stranger = frappe._dict(self.producer, parties=[("Customer", "_Test Customer 2")])
		self.assertRaises(frappe.PermissionError, withdraw_service_request, stranger, name, "Not mine.")
		self.assertRaises(frappe.PermissionError, get_service_request, stranger, name)
		self.assertEqual(status_of(name), ("Open", 0))


class TestSaveFromThePortal(PortalTestCase):
	"""A request saved from the portal's form, new or changed (CON-P014 rules 2, 5, 6; CON-P004 rule 4): the facility is
	the producer's through its links, and the service's setup and waste types are patched, as the bare rows have none,
	and so is naqel's value work (set_values, check_values)."""

	def setUp(self):
		super().setUp()
		for method in ("set_values", "check_values"):
			patch.object(ServiceRequest, method).start()
		patch("ozone.portal.requests._service_setup", return_value=SERVICE_SETUP).start()
		patch("ozone.portal.requests._waste_types", return_value=[]).start()
		self.addCleanup(patch.stopall)
		request()  # the bare masters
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

	def save(self, name: str | None, **values) -> dict:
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

	def test_a_new_request_is_open_once_saved(self):
		# CON-P014 criterion 1, the portal's half: no Draft and no Send, never submitted
		self.as_portal_user()
		# naqel's set_values resolves the Service Setup on a real save; the bare rows take the test one
		with patch.object(ServiceRequest, "set_values", lambda doc: doc.set("service_setup", SERVICE_SETUP)):
			saved = self.save(None, facility_uom=FACILITY_UOM, facility_measurement=50)
		self.assertEqual(status_of(saved["name"]), ("Open", 0))

	def test_an_open_or_clarified_request_is_changed_and_keeps_its_status(self):
		# CON-P014 criterion 2, the client's half (Mockup 16 Board 3)
		for status in ("Open", "Clarified"):
			name = request(status=status)
			self.as_portal_user()
			self.save(name, facility_measurement=240)
			self.assertEqual(status_of(name), (status, 0))
			self.assertEqual(frappe.db.get_value("Service Request", name, "facility_measurement"), 240)

	def test_saved_and_left_waiting_or_saved_and_clarified(self):
		waiting, clarified = request(status="Require Clarification"), request(status="Require Clarification")
		self.as_portal_user()
		self.save(waiting, facility_measurement=120)
		self.assertEqual(status_of(waiting), ("Require Clarification", 0))
		self.assertEqual(frappe.db.get_value("Service Request", waiting, "facility_measurement"), 120)
		self.save(clarified, facility_measurement=80, clarify=1)
		self.assertEqual(status_of(clarified), ("Clarified", 0))

	def test_facility_and_service_stay_as_first_saved(self):
		# CON-P014 rule 6: naqel's check_change, whatever the status the client changes it in
		for status in BEFORE_AN_OFFER:
			name = request(status=status)
			frappe.db.set_value("Service Request", name, "service_type", "_Test CRM Direct Service")
			self.as_portal_user()
			self.assertRaisesRegex(frappe.ValidationError, "stays as first saved", self.save, name)
			self.assertEqual(status_of(name), (status, 0))

	def test_a_request_that_moved_on_or_ended_is_not_saved(self):
		for status in ("Quotation", "Withdrawn"):
			name = request(status=status)
			self.as_portal_user()
			self.assertRaisesRegex(frappe.ValidationError, "can no longer change", self.save, name)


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


class TestRequestsStay(PortalTestCase):
	"""Every request stays on the Requests page, whatever became of it, and one that moved on is read only and opens
	what it became (CON-P021 rules 1, 2, 4; task CON-S032, replacing CON-Q091's "each ending listed once")."""

	def setUp(self):
		super().setUp()
		self.open_ = request(status="Open")
		self.withdrawn, self.rejected = request(status="Open"), request(status="Open")
		self.through_quotation, self.expired = request(status="Withdrawn"), request(status="Expired")
		self.rejected_quotation = quotation(
			self.through_quotation, status="Rejected", docstatus=0, rejection_reason="Too costly."
		)
		self.expired_quotation = quotation(self.expired, status="Expired", docstatus=0)
		self.quoted = request(status="Quotation")
		self.open_quotation = quotation(self.quoted, status="Open", docstatus=0)
		self.preparing = request(status="Quotation")  # the team prepares its quotation: none sent yet
		self.contracted = request(status="Contract")
		accepted = quotation(self.contracted, status="Contract", docstatus=1)
		self.contract = contract(
			docstatus=1,
			status="Active",
			document_type="Service Quotation",
			document_name=accepted,
			contract_date=nowdate(),
		)
		frappe.set_user(DESK_USER)
		change_status(
			frappe.get_doc("Service Request", self.rejected), REJECTED, "Outside the areas we serve."
		)
		self.as_portal_user()
		withdraw_service_request(self.producer, self.withdrawn, "No longer needed.")

	def test_every_request_stays_in_its_status(self):
		# CON-P021 criterion 1; CON-P004 criterion 8's reasons stay
		listed = {row.name: row for row in get_service_requests(self.producer)}
		expected = {
			self.open_: "Open",
			self.withdrawn: "Withdrawn",
			self.rejected: "Rejected",
			self.through_quotation: "Withdrawn",
			self.expired: "Expired",
			self.quoted: "Quotation",
			self.preparing: "Quotation",
			self.contracted: "Contract",
		}
		self.assertEqual({name: listed[name].status for name in expected}, expected)
		self.assertEqual(listed[self.withdrawn].status_reason, "No longer needed.")
		self.assertEqual(listed[self.rejected].status_reason, "Outside the areas we serve.")
		self.assertIsNone(listed[self.open_].status_reason)

	def test_a_moved_on_request_is_read_only_and_opens_what_it_became(self):
		# CON-P021 criterion 2
		listed = {row.name: row for row in get_service_requests(self.producer)}
		became = {
			self.quoted: ("Service Quotation", self.open_quotation),
			self.contracted: ("Service Contract", self.contract),
			self.through_quotation: ("Service Quotation", self.rejected_quotation),
			self.expired: ("Service Quotation", self.expired_quotation),
		}
		for name, (doctype, target) in became.items():
			for row in (listed[name], get_service_request(self.producer, name)):
				with self.subTest(request=name):
					self.assertTrue(row["read_only"])
					self.assertEqual((row["became"]["doctype"], row["became"]["name"]), (doctype, target))
					self.assertFalse(row["can_edit"] or row["can_withdraw"])
		self.assertEqual(str(listed[self.contracted].became["date"]), nowdate())
		# While the team prepares its quotation: read only, nothing yet to open
		self.assertTrue(listed[self.preparing].read_only)
		self.assertIsNone(listed[self.preparing].became)
		# Not moved on: the client's own moves, nothing to open
		for name in (self.open_, self.withdrawn, self.rejected):
			self.assertFalse(listed[name].read_only, name)
			self.assertIsNone(listed[name].became, name)
		self.assertTrue(listed[self.open_].can_withdraw)
		self.assertFalse(get_service_request(self.producer, self.contracted)["can_reply"])

	def test_the_filter_offers_every_status(self):
		# CON-P021 criterion 4
		statuses = [row["value"] for row in get_request_options(self.producer)["statuses"]]
		for status in ("Open", "Withdrawn", "Rejected", "Expired", "Quotation", "Contract"):
			self.assertIn(status, statuses)
		self.assertEqual(
			{row.name for row in get_service_requests(self.producer, {"status": "Contract"})},
			{self.contracted},
		)
