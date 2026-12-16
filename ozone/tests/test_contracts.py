"""The producer's contracts without naqel's Sales Order path (CON-S024): no payment on a contract, in the overview's
next steps or in the alerts, until the contract's own payment (CON-S019)."""

import frappe
from naqel.tests.contracts import contract

from ozone import hooks
from ozone.notifications import contract_issued
from ozone.portal.contracts import get_contracts
from ozone.portal.overview import get_overview
from ozone.tests.utils import PORTAL_USER, PortalTestCase


class TestContracts(PortalTestCase):
	def entry(self, name: str) -> dict | None:
		return next(
			(e for e in get_contracts(self.producer) if e["contract"] and e["contract"]["name"] == name), None
		)

	def test_a_contracts_entry_carries_no_payment(self):
		name = contract(docstatus=1, payment_requirement="Advance Payment", status="Unsigned")
		self.assertEqual(
			set(self.entry(name)["contract"]),
			{"name", "status", "status_label", "status_color", "contract_date", "can_sign", "signed"},
		)

	def test_a_draft_is_not_listed_even_when_its_service_requires_a_payment(self):
		for requirement in ("Advance Payment", "Full Payment"):
			self.assertIsNone(self.entry(contract(payment_requirement=requirement)))

	def test_the_next_step_is_to_sign_never_to_pay(self):
		contract(payment_requirement="Full Payment")
		name = contract(docstatus=1, payment_requirement="Full Payment", status="Unsigned")
		steps = [s for s in get_overview(self.producer)["next_steps"] if s["section"] == "contracts"]
		self.assertEqual([(s["kind"], s["name"]) for s in steps], [("sign", name)])
		self.assertNotIn("payment", steps[0])

	def test_only_the_issued_alert_is_hooked(self):
		self.assertNotIn("Sales Order", hooks.doc_events)
		self.assertNotIn("Payment Entry", hooks.doc_events)
		self.assertEqual(
			hooks.doc_events["Service Contract"], {"on_submit": "ozone.notifications.contract_issued"}
		)

	def test_the_producer_is_alerted_when_a_contract_is_issued(self):
		name = contract(docstatus=1, status="Unsigned")
		contract_issued(frappe.get_doc("Service Contract", name))
		self.assertTrue(
			frappe.db.exists(
				"Notification Log",
				{"for_user": PORTAL_USER, "document_type": "Service Contract", "document_name": name},
			)
		)
