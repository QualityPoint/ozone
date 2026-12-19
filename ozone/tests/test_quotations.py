"""The producer's answers to a quotation on the portal (tasks CON-S003, CON-S008; CON-P005 rules 2, 5, 10, criteria 1,
3, 4; CON-P008 rule 1): an Open or a Revised quotation is accepted, sent back for a revision or rejected, the last two
with a message naqel writes as the one comment, and a rejection Withdraws the request; past its Valid Till it can't be
answered. A Rejected quotation shows its reason, and a request that ended with its quotation stays on the Quotations
page. The quotations are naqel's bare rows, so their priced save is replaced by what it does next (on_update and its
hooks, then the Version), as naqel's own tests do."""

from unittest.mock import patch

import frappe
from bs4 import BeautifulSoup
from frappe.tests import UnitTestCase
from frappe.utils import add_days, nowdate
from naqel.naqel_contracting.doctype.service_quotation import service_quotation
from naqel.naqel_contracting.doctype.service_quotation.service_quotation import ServiceQuotation
from naqel.tests.contracts import contract
from naqel.tests.crm import quotation, request

from ozone.portal.comments import _plain_text
from ozone.portal.overview import get_overview
from ozone.portal.quotations import decide_quotation, get_quotation, get_quotations
from ozone.portal.requests import get_service_requests
from ozone.tests.utils import DESK_USER, PORTAL_USER, PortalTestCase

AWAITING = ("Open", "Revised")


def saved(doc, *args, **kwargs):
	"""The save once the status is set, as Document.save runs it: the status and a rejection's reason written (naqel's
	answers set both; CON-S011), then on_update with its hooks (sync_request_status moves the request; Ozone's
	quotation_sent alerts), then the Version of the change."""
	doc.load_doc_before_save()
	frappe.db.set_value(
		doc.doctype, doc.name, {"status": doc.status, "rejection_reason": doc.rejection_reason}
	)
	doc.run_method("on_update")
	doc.save_version()


def comments(name: str) -> list[frappe._dict]:
	return frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Service Quotation", "reference_name": name, "comment_type": "Comment"},
		fields=["content", "owner"],
	)


def alerts(name: str) -> list[str]:
	return frappe.get_all(
		"Notification Log",
		filters={"for_user": PORTAL_USER, "document_type": "Service Quotation", "document_name": name},
		pluck="subject",
	)


class TestQuotationAnswers(PortalTestCase):
	def setUp(self):
		super().setUp()
		patch.object(ServiceQuotation, "save", autospec=True, side_effect=saved).start()
		patch.object(service_quotation, "check_registration_document").start()
		self.addCleanup(patch.stopall)

	def quotation(
		self, status: str, valid_till: str | None = None, request_status: str = "Quotation"
	) -> tuple[str, str]:
		"""A sent quotation and its request, a Quotation as once the quotation follows it."""
		service_request = request(status=request_status)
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

	def test_open_and_revised_are_sent_back_for_a_revision(self):
		for status in AWAITING:
			name, service_request = self.quotation(status)
			self.as_portal_user()
			answer = decide_quotation(
				self.producer, name, "Revision Requested", "  Two containers are enough.  "
			)
			self.assertEqual(answer["status"], "Revision Requested")
			self.assertFalse(answer["can_decide"])
			self.assertIsNone(answer["reason"])
			# naqel writes the message as the one comment, under the client; the request waits for the revised one
			(comment,) = comments(name)
			self.assertIn("Two containers are enough.", comment.content)
			self.assertEqual(comment.owner, PORTAL_USER)
			self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Quotation")
			frappe.set_user("Administrator")

	def test_open_and_revised_are_rejected_with_the_reason(self):
		for status in AWAITING:
			name, service_request = self.quotation(status)
			self.as_portal_user()
			answer = decide_quotation(self.producer, name, "Rejected", "  The price is above our budget.  ")
			self.assertEqual(answer["status"], "Rejected")
			# naqel writes the reason as the one comment, under the client, and the panel shows it without its label
			(comment,) = comments(name)
			self.assertIn("The price is above our budget.", comment.content)
			self.assertEqual(comment.owner, PORTAL_USER)
			self.assertEqual(answer["reason"], "The price is above our budget.")
			self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Withdrawn")
			frappe.set_user("Administrator")

	def test_a_revision_request_and_a_rejection_need_a_message(self):
		name, service_request = self.quotation("Open")
		self.as_portal_user()
		for decision, refusal in (("Revision Requested", "Say what to change"), ("Rejected", "Say why")):
			for empty in (None, "   "):
				self.assertRaisesRegex(
					frappe.ValidationError, refusal, decide_quotation, self.producer, name, decision, empty
				)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")
		self.assertEqual(frappe.db.get_value("Service Request", service_request, "status"), "Quotation")
		self.assertEqual(comments(name), [])

	def test_only_naqels_answers(self):
		name, _request = self.quotation("Open")
		self.as_portal_user()
		self.assertRaisesRegex(
			frappe.ValidationError,
			"ask for a revision",
			decide_quotation,
			self.producer,
			name,
			"Expired",
			"x",
		)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")

	def test_past_its_valid_till_it_is_not_answered(self):
		name, service_request = self.quotation("Open", valid_till=add_days(nowdate(), -1))
		self.as_portal_user()
		self.assertFalse(get_quotation(self.producer, name)["can_decide"])
		# Nor offered in the list, though naqel's daily job hasn't marked it Expired yet
		(row,) = {r.name: r for r in get_quotations(self.producer)}[service_request].quotations
		self.assertFalse(row["can_decide"])
		for decision in ("Accepted", "Revision Requested", "Rejected"):
			self.assertRaisesRegex(
				frappe.ValidationError, "expired", decide_quotation, self.producer, name, decision, "x"
			)
		self.assertEqual(frappe.db.get_value("Service Quotation", name, "status"), "Open")

	def test_a_rejection_recorded_on_the_clients_behalf_shows_its_note(self):
		name, _request = self.quotation("Revised")
		# The desk user's role is the one Naqel Settings names for answering on the client's behalf (rolled back)
		frappe.db.set_single_value("Naqel Settings", "quotation_acceptance_role", "Sales User")
		frappe.set_user(DESK_USER)
		frappe.get_doc("Service Quotation", name).answer_on_client_behalf(
			"Rejected", "Phoned: the site is too far.\nThey will write."
		)
		self.as_portal_user()
		self.assertEqual(
			get_quotation(self.producer, name)["reason"], "Phoned: the site is too far.\nThey will write."
		)

	def test_the_reason_is_naqels_field_whatever_the_comments_say(self):
		# naqel's Rejection Reason is what the portal shows, in the list and the panel; the comments are the thread
		# only (CON-Q046, CON-Q048; task CON-S012)
		name, service_request = self.quotation("Rejected", request_status="Withdrawn")
		frappe.db.set_value("Service Quotation", name, "rejection_reason", "The site is too far.")
		frappe.get_doc("Service Quotation", name).add_comment("Comment", "<b>Rejected</b>: Another reason.")
		self.as_portal_user()
		self.assertEqual(get_quotation(self.producer, name)["reason"], "The site is too far.")
		(row,) = {r.name: r for r in get_quotations(self.producer)}[service_request].quotations
		self.assertEqual(row["reason"], "The site is too far.")
		# A reason left on a quotation no longer Rejected isn't shown
		frappe.set_user("Administrator")
		frappe.db.set_value("Service Quotation", name, "status", "Expired")
		self.as_portal_user()
		self.assertIsNone(get_quotation(self.producer, name)["reason"])

	def test_ended_quotations_stay_listed(self):
		rejected, withdrawn = self.quotation("Open")
		expired, expired_request = self.quotation(
			"Expired", valid_till=add_days(nowdate(), -2), request_status="Expired"
		)
		open_, quoted = self.quotation("Open")
		withdrawn_early = request(status="Withdrawn")
		self.as_portal_user()
		decide_quotation(self.producer, rejected, "Rejected", "We found a provider closer to the site.")

		listed = {row.name: row for row in get_quotations(self.producer)}
		# A request that ended with its quotation stays, with the reason or the Valid Till (CON-Q037)
		(last,) = listed[withdrawn].quotations
		self.assertEqual((last["name"], last["status"]), (rejected, "Rejected"))
		self.assertEqual(last["reason"], "We found a provider closer to the site.")
		(last,) = listed[expired_request].quotations
		self.assertEqual((last["name"], last["status"]), (expired, "Expired"))
		self.assertEqual(str(last["valid_till"]), add_days(nowdate(), -2))
		self.assertIsNone(last["reason"])
		self.assertEqual(listed[quoted].quotations[0]["name"], open_)
		self.assertTrue(listed[quoted].quotations[0]["can_decide"])
		# Withdrawn before any quotation: it never was one
		self.assertNotIn(withdrawn_early, listed)

	def test_a_submitted_quotation_stays_read_only(self):
		# CON-P021 criterion 3 (CON-Q131; task CON-S032): with its contract, or while the team prepares it
		contracted_request, preparing_request = request(status="Contract"), request(status="Quotation")
		contracted = quotation(contracted_request, status="Contract", docstatus=1)
		accepted = quotation(preparing_request, status="Accepted", docstatus=1)
		issued = contract(
			docstatus=1,
			status="Active",
			document_type="Service Quotation",
			document_name=contracted,
			contract_date=nowdate(),
		)
		self.as_portal_user()

		listed = {row.name: row for row in get_quotations(self.producer)}
		(row,) = listed[contracted_request].quotations
		self.assertEqual((row["name"], row["status"], row["contract"]), (contracted, "Contract", issued))
		self.assertTrue(row["read_only"])
		self.assertFalse(row["can_decide"] or row["preparing"])
		(row,) = listed[preparing_request].quotations
		self.assertEqual((row["name"], row["status"], row["contract"]), (accepted, "Accepted", None))
		self.assertTrue(row["read_only"] and row["preparing"])

		opened = get_quotation(self.producer, contracted)
		self.assertEqual((opened["contract"], str(opened["contract_date"])), (issued, nowdate()))
		self.assertTrue(opened["read_only"])
		self.assertFalse(opened["can_decide"])
		self.assertTrue(get_quotation(self.producer, accepted)["preparing"])

	def test_the_counts_are_what_each_page_lists(self):
		# CON-P021 criterion 9: each count is its page's list, a submitted quotation and an ended one included
		self.as_portal_user()
		before = get_overview(self.producer)["counts"]
		frappe.set_user("Administrator")
		self.quotation("Open")
		quotation(request(status="Contract"), status="Contract", docstatus=1)
		self.quotation("Expired", valid_till=add_days(nowdate(), -2), request_status="Expired")
		request(status="Withdrawn")
		self.as_portal_user()
		counts = get_overview(self.producer)["counts"]
		self.assertEqual(
			counts["quotations"], sum(len(row.quotations) for row in get_quotations(self.producer))
		)
		self.assertEqual(counts["service_requests"], len(get_service_requests(self.producer)))
		self.assertEqual(counts["quotations"] - before["quotations"], 3)
		self.assertEqual(counts["service_requests"] - before["service_requests"], 4)

	def test_the_client_is_alerted_when_a_quotation_comes_back_revised(self):
		name, _request = self.quotation("Revision Requested")
		frappe.set_user(DESK_USER)
		doc = frappe.get_doc("Service Quotation", name)
		# What send_to_client does once priced: Revised, saved (on_update runs the hook)
		doc.status = "Revised"
		doc.save()
		self.assertEqual(alerts(name), [f"Quotation {name} was revised and is ready for your answer."])
		# Saved again unchanged, it alerts no more
		frappe.get_doc("Service Quotation", name).save()
		self.assertEqual(len(alerts(name)), 1)
		# Its own answers alert nobody
		self.as_portal_user()
		decide_quotation(self.producer, name, "Rejected", "Still too high.")
		self.assertEqual(len(alerts(name)), 1)

	def test_next_steps_answer_only_within_the_valid_till(self):
		open_, _request = self.quotation("Open")
		revised, _request = self.quotation("Revised")
		past, _request = self.quotation("Revised", valid_till=add_days(nowdate(), -1))
		self.as_portal_user()
		steps = {step.get("name"): step["kind"] for step in get_overview(self.producer)["next_steps"]}
		self.assertEqual(steps[open_], "quotation")
		self.assertEqual(steps[revised], "revised")
		self.assertNotIn(past, steps)


class TestCommentText(UnitTestCase):
	"""A comment of the thread as plain text: its lines and blank lines kept, a status in bold kept on its line."""

	def text(self, content: str) -> str:
		return _plain_text(BeautifulSoup(content, "html.parser"))

	def test_keeps_its_lines_and_blank_lines(self):
		self.assertEqual(self.text("<blockquote>Quoted</blockquote><p>Answer</p>"), "Quoted\nAnswer")
		self.assertEqual(self.text("<pre>code</pre>\n<p>after</p>"), "code\nafter")
		self.assertEqual(self.text("<p>first</p>\n<p>second</p>"), "first\nsecond")
		self.assertEqual(self.text("a<br><br>b"), "a\n\nb")
		self.assertEqual(self.text("a<br><br><br><br>b"), "a\n\nb")

	def test_keeps_a_status_in_bold_on_its_line(self):
		self.assertEqual(self.text("<b>Rejected</b>: Too far."), "Rejected: Too far.")
