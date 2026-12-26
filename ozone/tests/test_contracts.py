"""The producer's contracts and their payment by a reported bank transfer (CON-P009 rules 3, 8 to 10; task CON-S019)
or online (rule 11; task CON-S027): the payment panel's states, the report, Pay Online and the return from the
checkout, the overview's next steps and the alerts. naqel's side (the draft Payment Entry, Refuse Transfer; the
Payment Request and its checkout) is CON-S016's and CON-S026's, tested there.

Contracts are naqel's bare rows of _Test Company (naqel/tests/contracts.py), awaiting an advance of 300 of 1,000; the
company's default Bank Account is made here. The receipt is an external URL, so no file is written."""

from unittest.mock import patch

import frappe
from erpnext.accounts.doctype.account.test_account import create_account
from frappe.utils import nowdate
from naqel.tests.contracts import contract
from naqel.tests.test_contract_payment import pay, submitted
from naqel.tests.test_contract_payment_request import MODULE, PAYMENT_URL, gateway_account, request
from naqel.utils.contract.listed_payments import take_off_payment
from naqel.utils.contract.transfer import pending_transfer, refuse_transfer

from ozone import hooks
from ozone.api import portal
from ozone.notifications import contract_issued, transfer_refused
from ozone.portal.contracts import (
	get_contract_print,
	get_contracts,
	pay_online,
	report_transfer,
	return_page,
)
from ozone.portal.overview import get_overview
from ozone.tests.utils import PORTAL_USER, PortalTestCase

IBAN = "SA0380000000608010167519"
NUMBER = "778123"
REASON = "The amount hasn't reached the company's account."


def bank_account() -> str:
	"""_Test Company's default company Bank Account, on a Bank ledger account of its own."""
	ledger = create_account(
		parent_account="Bank Accounts - _TC",
		account_name="_Test Ozone Transfer Bank",
		company="_Test Company",
		account_type="Bank",
	)
	bank = frappe.get_doc({"doctype": "Bank", "bank_name": "_Test Ozone Bank"}).insert(
		ignore_if_duplicate=True
	)
	return (
		frappe.get_doc(
			{
				"doctype": "Bank Account",
				"account_name": "_Test Ozone Account",
				"bank": bank.name,
				"iban": IBAN,
				"is_company_account": 1,
				"is_default": 1,
				"account": ledger,
				"company": "_Test Company",
			}
		)
		.insert()
		.name
	)


class TestContracts(PortalTestCase):
	def setUp(self):
		super().setUp()
		# ERPNext's setup wizard makes it, which a fresh site (CI) never runs
		frappe.get_doc(
			{"doctype": "Mode of Payment", "mode_of_payment": "Wire Transfer", "type": "Bank"}
		).insert(ignore_if_duplicate=True)
		self.bank_account = bank_account()
		patcher = patch("naqel.utils.contract.transfer.notify_readers")
		patcher.start()
		self.addCleanup(patcher.stop)

	def entry(self, name: str) -> dict | None:
		return next(
			(e for e in get_contracts(self.producer) if e["contract"] and e["contract"]["name"] == name), None
		)

	def report(self, name: str, amount: float = 300) -> list[dict]:
		"""The portal user reports a transfer, with the receipt it uploaded (its own File)."""
		self.as_portal_user()
		receipt = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "transfer-receipt.pdf",
				"file_url": "https://example.com/receipt.pdf",
			}
		).insert(ignore_permissions=True)
		try:
			return report_transfer(self.producer, name, NUMBER, nowdate(), amount, receipt.file_url)
		finally:
			frappe.set_user("Administrator")

	def alerts(self, name: str) -> list:
		return frappe.get_all(
			"Notification Log",
			filters={"for_user": PORTAL_USER, "document_type": "Service Contract", "document_name": name},
			fields=["subject", "source_doctype", "source_name", "email_content"],
			order_by="creation asc",
		)

	def subjects(self, name: str) -> list[str]:
		return [alert.subject for alert in self.alerts(name)]

	def received(self, amount: float, name: str) -> str:
		money = frappe.format(amount, {"fieldtype": "Currency", "options": "INR"})
		return f"{money} received for contract {name}. Thank you."

	def test_a_contract_awaiting_payment_shows_what_to_pay_and_where(self):
		# Mockup 11 Boards 1, 2; CON-P009 criterion 10: the company's default Bank Account and the contract's number
		name = submitted()
		payment = self.entry(name)["contract"]["payment"]
		self.assertEqual(
			(payment["required"], payment["received"], payment["to_pay"], payment["currency"]),
			(300, 0, 300, "INR"),
		)
		self.assertEqual(
			payment["bank"],
			{
				"bank": "_Test Ozone Bank",
				"account_name": "_Test Ozone Account",
				"iban": IBAN,
				"reference": name,
			},
		)
		self.assertIsNone(payment["under_review"])
		self.assertIsNone(payment["refused"])

	def test_no_bank_account_no_transfer(self):
		frappe.db.set_value("Bank Account", self.bank_account, "is_default", 0)
		self.assertIsNone(self.entry(submitted())["contract"]["payment"]["bank"])

	def test_only_a_contract_awaiting_payment_has_a_payment_panel(self):
		name = contract(docstatus=1, payment_requirement="Advance Payment", status="Active")
		self.assertIsNone(self.entry(name)["contract"]["payment"])

	def test_the_portal_reports_a_transfer_then_shows_it_under_review(self):
		# CON-P009 criterion 6: a draft Payment Entry holds it, the contract still Awaiting Payment (Board 3)
		name = submitted()
		entries = self.report(name)
		draft = pending_transfer(name)
		self.assertTrue(draft)
		self.assertEqual(frappe.db.get_value("Payment Entry", draft, "owner"), PORTAL_USER)
		contract_entry = next(e for e in entries if e["contract"] and e["contract"]["name"] == name)
		self.assertEqual(contract_entry["contract"]["status"], "Awaiting Payment")
		review = contract_entry["contract"]["payment"]["under_review"]
		self.assertEqual((review["number"], review["amount"]), (NUMBER, 300))

	def test_a_transfer_is_reported_for_ones_own_contract_only(self):
		name = submitted(customer="_Test Customer 1", customer_name="_Test Customer 1")
		with self.assertRaises(frappe.PermissionError):
			self.report(name)
		self.assertIsNone(pending_transfer(name))

	def test_a_refused_transfer_shows_its_reason_and_tells_the_client(self):
		# CON-P009 criterion 8: the client notified with the reason; the panel shows it and offers a new report
		name = submitted()
		self.report(name)
		draft = pending_transfer(name)
		refuse_transfer(draft, REASON)
		self.assertEqual(len(self.alerts(name)), 1)
		alert = self.alerts(name)[-1]
		self.assertEqual(alert.subject, f"Your bank transfer for contract {name} was refused: {REASON}")
		self.assertEqual((alert.source_doctype, alert.source_name), ("Payment Entry", draft))
		payment = self.entry(name)["contract"]["payment"]
		self.assertIsNone(payment["under_review"])
		self.assertEqual(
			payment["refused"],
			{"number": NUMBER, "date": nowdate(), "amount": 300, "currency": "INR", "reason": REASON},
		)
		self.assertTrue(payment["bank"])  # Report a Bank Transfer again

	def test_only_a_reported_draft_refused_with_a_reason_alerts(self):
		name = submitted()
		desk = pay(name, 100, submit=False)
		transfer_refused(desk)
		desk.flags.refusal_reason = REASON
		transfer_refused(desk)
		self.report(name)
		reported = frappe.get_doc("Payment Entry", pending_transfer(name))
		transfer_refused(reported)  # deleted without Refuse Transfer: no reason
		self.assertFalse([a for a in self.alerts(name) if a.source_doctype])

	def test_a_received_payment_tells_the_client(self):
		# Mockup 11 Board 4, from the contract's Payment Entry; then only the signature is missing (Board 3)
		name = submitted()
		pay(name)
		self.assertEqual(self.subjects(name), [self.received(300, name)])
		frappe.db.set_value("Service Contract", name, "status", "Unsigned")
		entry = self.entry(name)["contract"]
		self.assertIsNone(entry["payment"])
		self.assertTrue(entry["payment_received"])

	def test_the_client_is_told_what_the_contract_took(self):
		# CON-S067: more than it owes is the customer's own money; a payment for no contract, or a draft, says nothing
		name = submitted()
		pay(name, 1200)
		self.assertEqual(self.subjects(name), [self.received(1000, name)])
		other = submitted()
		draft = pay(other, submit=False)
		self.assertEqual(self.subjects(other), [])
		take_off_payment(draft)
		draft = frappe.get_doc("Payment Entry", draft.name)
		draft.submit()
		self.assertEqual(self.subjects(other), [])

	def test_an_online_payment_tells_the_client(self):
		# Made by Moyasar's confirmation, with no reference to the contract (naqel's CON-S057)
		self.online()
		name = submitted()
		paid = request(name)
		paid.submit()
		paid.set_as_paid()
		self.assertEqual(self.subjects(name), [self.received(300, name)])

	def test_a_confirmed_transfer_tells_the_client(self):
		# The client's own reported draft, submitted by Accounts once the money is in the bank
		name = submitted()
		self.report(name)
		frappe.get_doc("Payment Entry", pending_transfer(name)).submit()
		self.assertEqual(self.subjects(name), [self.received(300, name)])

	def test_an_issued_contract_awaiting_payment_asks_to_be_paid(self):
		name = submitted()
		contract_issued(frappe.get_doc("Service Contract", name))
		self.assertEqual(
			self.alerts(name)[-1].subject, f"Contract {name} is issued: pay to have it take effect."
		)
		other = contract(docstatus=1, status="Unsigned")
		contract_issued(frappe.get_doc("Service Contract", other))
		self.assertEqual(self.alerts(other)[-1].subject, f"Contract {other} has been issued.")

	def test_the_next_step_is_to_pay_then_to_wait_for_the_review(self):
		# Mockup 11 Board 4
		name = submitted()

		def steps():
			return [
				(s["kind"], s["name"], s.get("amount"))
				for s in get_overview(self.producer)["next_steps"]
				if s["section"] == "contracts"
			]

		self.assertEqual(steps()[0], ("pay", name, 300))
		self.report(name)
		self.assertEqual(steps()[0], ("transfer_review", name, 300))

	def test_a_draft_is_not_listed_even_when_its_service_requires_a_payment(self):
		for requirement in ("Advance Payment", "Full Payment"):
			self.assertIsNone(self.entry(contract(payment_requirement=requirement)))

	def test_printing_keeps_the_clients_session(self):
		# Frappe saves the session after the request: one emptied while printing logs the client out
		name = submitted()
		self.as_portal_user()
		frappe.session.sid = "the-client-sid"
		frappe.session.data.csrf_token = "the-client-token"
		self.assertIn(name, get_contract_print(self.producer, name)["html"])
		self.assertEqual(
			(frappe.session.user, frappe.session.sid, frappe.session.data.csrf_token),
			(PORTAL_USER, "the-client-sid", "the-client-token"),
		)

	def test_the_client_prints_the_default_format_whatever_its_roles(self):
		# A format's roles limit the Desk's users, not the client reading its own contract
		print_format = frappe.get_doc(
			{
				"doctype": "Print Format",
				"name": "_Test Ozone Desk Format",
				"doc_type": "Service Contract",
				"standard": "No",
				"custom_format": 1,
				"print_format_type": "Jinja",
				"html": "<p>Desk format of {{ doc.name }}</p>",
				"roles": [{"role": "Sales User"}],
			}
		).insert()
		name = submitted()
		self.as_portal_user()
		with patch.object(frappe.get_meta("Service Contract"), "default_print_format", print_format.name):
			self.assertIn(f"Desk format of {name}", get_contract_print(self.producer, name)["html"])

	def test_the_payment_alerts_are_hooked(self):
		self.assertNotIn("Sales Order", hooks.doc_events)
		self.assertEqual(
			hooks.doc_events["Payment Entry"],
			{
				"on_submit": "ozone.notifications.payment_received",
				"on_trash": "ozone.notifications.transfer_refused",
			},
		)

	def test_report_transfer_is_a_post(self):
		self.assertEqual(
			tuple(frappe.allowed_http_methods_for_whitelisted_func[portal.report_transfer]), ("POST",)
		)

	# Pay Online (CON-P009 rule 11; task CON-S027)

	def online(self):
		"""_Test Company takes payments online: naqel's test gateway, its link and email patched (no network)."""
		gateway_account()
		for target, kwargs in (
			(f"{MODULE}.PaymentRequest.send_email", {"return_value": None}),
			(f"{MODULE}.PaymentRequest.get_payment_url", {"return_value": PAYMENT_URL}),
			(f"{MODULE}._get_payment_gateway_controller", {}),
		):
			patcher = patch(target, **kwargs)
			patcher.start()
			self.addCleanup(patcher.stop)

	def can_pay_online(self, name: str) -> bool:
		return self.entry(name)["contract"]["payment"]["can_pay_online"]

	def test_pay_online_gives_the_checkout_of_ones_own_contract(self):
		# CON-P009 criterion 11, the portal's side: naqel's contract_payment_url, its submitted request (tested there)
		self.online()
		name = submitted()
		self.assertTrue(self.can_pay_online(name))
		self.as_portal_user()
		self.assertEqual(pay_online(self.producer, name), {"url": PAYMENT_URL})
		other = submitted(customer="_Test Customer 1", customer_name="_Test Customer 1")
		with self.assertRaises(frappe.PermissionError):
			pay_online(self.producer, other)

	def test_a_gateway_giving_no_checkout_is_refused(self):
		# A misconfigured gateway: the client stays on the page, told it can't be paid online
		self.online()
		name = submitted()
		self.as_portal_user()
		with (
			patch("ozone.portal.contracts.contract_payment_url", return_value=None),
			self.assertRaisesRegex(frappe.ValidationError, "can't be paid online now"),
		):
			pay_online(self.producer, name)

	def test_no_pay_online_while_a_transfer_is_under_review(self):
		# CON-Q113: one payment at a time; refused, the panel offers it again (Board 3)
		self.online()
		name = submitted()
		self.report(name)
		self.assertFalse(self.can_pay_online(name))
		with self.assertRaisesRegex(frappe.ValidationError, "can't be paid online now"):
			pay_online(self.producer, name)
		refuse_transfer(pending_transfer(name), REASON)
		self.assertTrue(self.can_pay_online(name))

	def test_no_pay_online_without_online_payments(self):
		# A company taking no payments online in the contract's currency
		name = submitted(currency="EUR")
		self.assertFalse(self.can_pay_online(name))
		with self.assertRaisesRegex(frappe.ValidationError, "can't be paid online now"):
			pay_online(self.producer, name)

	def test_no_pay_online_once_the_desks_request_is_part_paid(self):
		# CON-Q114: its link charges its whole amount, and it still asks what is left: no checkout to give
		self.online()
		name = submitted()
		request(name).submit()
		pay(name, 100)
		self.assertFalse(self.can_pay_online(name))

	def test_only_the_advance_is_paid_online(self):
		# CON-Q112: once the advance is received the panel goes, Pay Online with it
		self.online()
		name = submitted()
		pay(name, 300)
		self.assertIsNone(self.entry(name)["contract"]["payment"])
		with self.assertRaisesRegex(frappe.ValidationError, "can't be paid online now"):
			pay_online(self.producer, name)

	def test_the_payer_returns_to_the_contracts_page(self):
		# CON-Q115: Moyasar's moyasar_return_page hook, in the request's language
		name = submitted()
		frappe.get_doc(
			{
				"doctype": "Payment Request",
				"name": "_Test Ozone Pay Online",
				"reference_doctype": "Service Contract",
				"reference_name": name,
			}
		).db_insert()
		with patch.object(frappe.local, "lang", "ar"):
			self.assertEqual(return_page("Payment Request", "_Test Ozone Pay Online"), "/dashboard/contracts")
		with patch.object(frappe.local, "lang", "en"):
			self.assertEqual(
				return_page("Payment Request", "_Test Ozone Pay Online"), "/en/dashboard/contracts"
			)
		self.assertIsNone(return_page("Service Contract", name))
		self.assertIsNone(return_page("Payment Request", "no such request"))

	def test_pay_online_is_a_post_and_the_return_page_is_hooked(self):
		self.assertEqual(
			tuple(frappe.allowed_http_methods_for_whitelisted_func[portal.pay_online]), ("POST",)
		)
		self.assertEqual(hooks.moyasar_return_page, ["ozone.portal.contracts.return_page"])
