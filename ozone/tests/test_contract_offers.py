"""The producer answers a contract offered to it on the portal (CON-P006 rules 3, 7; CON-P016 rule 1; CON-P023 rules 11,
12; task CON-S020): an Open or Revised contract is accepted, sent back for a revision or rejected, the last two with a
message naqel writes as the one comment; one past its Valid Till isn't answered; a Rejected one shows its reason; the
client is alerted when it is offered or comes back Revised, and the overview counts it as a step. The contracts are
naqel's bare rows (naqel/tests/contracts.py), so the priced save is replaced by what it does next (the status and
reason written), as test_quotations.py does for quotations."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, nowdate
from naqel.naqel_contracting.doctype.service_contract.service_contract import ServiceContract
from naqel.tests.contracts import contract

from ozone import hooks
from ozone.api import portal
from ozone.notifications import contract_offered
from ozone.portal.contracts import (
	OFFER_STATUSES,
	decide_contract,
	get_contract_thread,
	get_contracts,
)
from ozone.portal.overview import get_overview
from ozone.tests.utils import PORTAL_USER, PortalTestCase

AWAITING = ("Open", "Revised")


def saved(doc, *args, **kwargs):
	"""The save once the status is set: the status and a rejection's reason written, as set_client_decision leaves
	them (the Version and the request's follow-up are naqel's)."""
	frappe.db.set_value(
		doc.doctype, doc.name, {"status": doc.status, "rejection_reason": doc.rejection_reason}
	)


def comments(name: str) -> list[frappe._dict]:
	return frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Service Contract", "reference_name": name, "comment_type": "Comment"},
		fields=["content", "owner"],
	)


def alerts(name: str) -> list[str]:
	return frappe.get_all(
		"Notification Log",
		filters={"for_user": PORTAL_USER, "document_type": "Service Contract", "document_name": name},
		pluck="subject",
	)


class TestContractOffers(PortalTestCase):
	def setUp(self):
		super().setUp()
		patch.object(ServiceContract, "save", autospec=True, side_effect=saved).start()
		self.addCleanup(patch.stopall)

	def offer(self, status: str = "Open", valid_till: str | None = None, **fields) -> str:
		"""A draft contract offered to the client, as the team sends it."""
		return contract(
			docstatus=0,
			status=status,
			valid_till=valid_till or add_days(nowdate(), 3),
			contract_date=add_days(nowdate(), -5),
			**fields,
		)

	def entry(self, name: str) -> dict:
		return next(
			e for e in get_contracts(self.producer) if e["contract"] and e["contract"]["name"] == name
		)

	def test_an_offered_contract_is_listed_with_its_offer(self):
		"""Mockup 13 Board 1: amount to pay, Valid Till, and whether it awaits the answer."""
		for status in AWAITING:
			name = self.offer(status)
			listed = self.entry(name)
			self.assertEqual(listed["amount"], 1000)
			offer = listed["contract"]["offer"]
			self.assertTrue(offer["can_decide"])
			self.assertEqual(str(offer["valid_till"]), add_days(nowdate(), 3))
			self.assertIsNone(offer["reason"])

	def test_the_other_statuses_wait_or_are_over(self):
		for status in ("Revision Requested", "Accepted", "Rejected", "Expired"):
			offer = self.entry(self.offer(status))["contract"]["offer"]
			self.assertFalse(offer["can_decide"], status)

	def test_past_its_valid_till_it_is_not_answered(self):
		name = self.offer("Open", valid_till=add_days(nowdate(), -1))
		late = self.entry(name)["contract"]
		self.assertFalse(late["offer"]["can_decide"])
		# It reads as Expired, in the colour of an Expired one, though the daily job hasn't marked it yet
		expired = self.entry(self.offer("Expired", valid_till=add_days(nowdate(), -20)))["contract"]
		self.assertEqual((late["status"], late["status_label"]), ("Open", "Expired"))
		self.assertEqual(late["status_color"], expired["status_color"])
		self.as_portal_user()
		self.assertRaisesRegex(
			frappe.ValidationError,
			"Valid Till|expired|Expired",
			decide_contract,
			self.producer,
			name,
			"Accepted",
		)
		self.assertEqual(frappe.db.get_value("Service Contract", name, "status"), "Open")

	def test_a_rejected_contract_shows_its_reason(self):
		name = self.offer("Rejected", rejection_reason="We found a provider closer to the cafe.")
		offer = self.entry(name)["contract"]["offer"]
		self.assertEqual(offer["reason"], "We found a provider closer to the cafe.")

	def test_a_renewal_says_what_it_renews(self):
		renewed = contract(docstatus=1)
		name = self.offer("Open", is_renewal=1, renewal_of=renewed)
		self.assertEqual(self.entry(name)["contract"]["offer"]["renewal_of"], renewed)
		self.assertIsNone(self.entry(self.offer("Open"))["contract"]["offer"]["renewal_of"])

	def test_an_issued_contract_is_no_offer(self):
		name = contract(docstatus=1)
		self.assertIsNone(self.entry(name)["contract"]["offer"])
		self.as_portal_user()
		self.assertRaises(frappe.PermissionError, decide_contract, self.producer, name, "Accepted")

	def test_a_draft_contract_is_not_shown(self):
		name = contract(docstatus=0)
		self.assertNotIn(name, [e["contract"]["name"] for e in get_contracts(self.producer) if e["contract"]])

	def test_open_and_revised_are_accepted(self):
		for status in AWAITING:
			name = self.offer(status)
			self.as_portal_user()
			contracts = decide_contract(self.producer, name, "Accepted", "typed, not sent")
			offer = next(e for e in contracts if e["contract"] and e["contract"]["name"] == name)["contract"]
			self.assertEqual(offer["status"], "Accepted")
			self.assertFalse(offer["offer"]["can_decide"])
			# An acceptance carries no comment
			self.assertEqual(comments(name), [])
			frappe.set_user("Administrator")

	def test_open_and_revised_are_sent_back_for_a_revision(self):
		for status in AWAITING:
			name = self.offer(status)
			self.as_portal_user()
			decide_contract(self.producer, name, "Revision Requested", "  Twice a week from March.  ")
			self.assertEqual(frappe.db.get_value("Service Contract", name, "status"), "Revision Requested")
			(comment,) = comments(name)
			self.assertIn("Twice a week from March.", comment.content)
			self.assertEqual(comment.owner, PORTAL_USER)
			frappe.set_user("Administrator")

	def test_open_and_revised_are_rejected_with_the_reason(self):
		for status in AWAITING:
			name = self.offer(status)
			self.as_portal_user()
			contracts = decide_contract(self.producer, name, "Rejected", "  Above our budget.  ")
			offer = next(e for e in contracts if e["contract"] and e["contract"]["name"] == name)["contract"]
			self.assertEqual(offer["status"], "Rejected")
			self.assertEqual(offer["offer"]["reason"], "Above our budget.")
			(comment,) = comments(name)
			self.assertEqual(comment.owner, PORTAL_USER)
			frappe.set_user("Administrator")

	def test_a_revision_request_and_a_rejection_need_a_message(self):
		name = self.offer("Open")
		self.as_portal_user()
		for decision, refusal in (("Revision Requested", "Say what to change"), ("Rejected", "Say why")):
			for empty in (None, "   "):
				self.assertRaisesRegex(
					frappe.ValidationError, refusal, decide_contract, self.producer, name, decision, empty
				)
		self.assertEqual(frappe.db.get_value("Service Contract", name, "status"), "Open")
		self.assertEqual(comments(name), [])

	def test_only_naqels_answers(self):
		name = self.offer("Open")
		self.as_portal_user()
		self.assertRaises(frappe.ValidationError, decide_contract, self.producer, name, "Contract")
		self.assertRaises(frappe.ValidationError, decide_contract, self.producer, name, "Expired", "x")

	def test_a_long_message_is_refused(self):
		name = self.offer("Open")
		self.as_portal_user()
		self.assertRaisesRegex(
			frappe.ValidationError, "under 4000", decide_contract, self.producer, name, "Rejected", "x" * 4001
		)

	def test_another_producers_contract_is_not_answered(self):
		other = contract(
			docstatus=0, status="Open", customer="_Test Other Customer", valid_till=add_days(nowdate(), 3)
		)
		self.as_portal_user()
		self.assertRaises(frappe.PermissionError, decide_contract, self.producer, other, "Accepted")
		self.assertRaises(frappe.PermissionError, get_contract_thread, self.producer, other)

	def test_the_thread_is_read_only_with_its_status(self):
		name = self.offer("Open")
		self.as_portal_user()
		decide_contract(self.producer, name, "Revision Requested", "Please add Fridays.")
		thread = get_contract_thread(self.producer, name)
		self.assertEqual(thread["status"], "Revision Requested")
		self.assertFalse(thread["can_reply"])
		self.assertIn("Please add Fridays.", thread["comments"][0]["text"])

	def test_the_endpoints_take_post_to_answer_and_get_to_read(self):
		self.assertEqual(
			tuple(frappe.allowed_http_methods_for_whitelisted_func[portal.decide_contract]), ("POST",)
		)
		self.assertIn("GET", frappe.allowed_http_methods_for_whitelisted_func[portal.get_contract_thread])

	def test_the_client_is_alerted_when_a_contract_is_offered_or_comes_back_revised(self):
		for status, text in (
			("Open", "is ready for your answer."),
			("Revised", "was revised and is ready for your answer."),
		):
			name = self.offer(status)
			doc = frappe.get_doc("Service Contract", name)
			doc.get_doc_before_save = lambda: frappe._dict(status="Draft")
			contract_offered(doc)
			self.assertEqual(alerts(name), [f"Contract {name} {text}"])
			# Saved again with the status unchanged, it alerts no more
			doc.get_doc_before_save = lambda status=status: frappe._dict(status=status)
			contract_offered(doc)
			self.assertEqual(len(alerts(name)), 1)

	def test_no_alert_for_the_clients_own_answers_or_an_issued_contract(self):
		name = self.offer("Rejected")
		doc = frappe.get_doc("Service Contract", name)
		doc.get_doc_before_save = lambda: frappe._dict(status="Open")
		contract_offered(doc)
		issued = frappe.get_doc("Service Contract", contract(docstatus=1, status="Open"))
		issued.get_doc_before_save = lambda: frappe._dict(status="Draft")
		contract_offered(issued)
		self.assertEqual((alerts(name), alerts(issued.name)), ([], []))

	def test_the_alert_is_hooked_on_update(self):
		self.assertEqual(
			hooks.doc_events["Service Contract"]["on_update"], "ozone.notifications.contract_offered"
		)

	def test_next_steps_answer_only_within_the_valid_till(self):
		open_, revised = self.offer("Open"), self.offer("Revised")
		past = self.offer("Revised", valid_till=add_days(nowdate(), -1))
		done = self.offer("Accepted")
		self.as_portal_user()
		steps = {step.get("name"): step for step in get_overview(self.producer)["next_steps"]}
		self.assertEqual(steps[open_]["kind"], "contract")
		self.assertEqual(steps[revised]["kind"], "revisedContract")
		self.assertEqual((steps[open_]["section"], steps[open_]["amount"]), ("contracts", 1000))
		self.assertNotIn(past, steps)
		self.assertNotIn(done, steps)

	def test_the_offer_statuses_are_naqels_client_statuses_but_the_contract(self):
		self.assertEqual(
			OFFER_STATUSES, ("Open", "Revision Requested", "Revised", "Accepted", "Rejected", "Expired")
		)
