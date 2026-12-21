"""The printed contract (Ozone's Waste Transport Contract, on the Service Quotation) shows no contact or address of its
parties (naqel CON-P027 rule 5, task CON-S045): the first party's location is its facility's, and neither party has a
phone, email or address line, in the data or on the page."""

from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from ozone import contract_print
from ozone.contract_print import _first_party, _second_party

FORMAT = (
	Path(contract_print.__file__).parent
	/ "ozone/print_format/waste_transport_contract/waste_transport_contract.html"
)
CONTACT_LABELS = ("أرقام التواصل", "رقم التواصل", "البريد الإلكتروني", "الايميل الالكتروني", "العنوان")


class TestContractPrintWithoutContacts(IntegrationTestCase):
	def test_the_first_party_has_its_facilitys_location_and_no_contact(self):
		# a quotation that still holds a stale address and contact (its old columns) prints neither
		doc = frappe._dict(
			quotation_to=None,
			party_name=None,
			customer_name="مقهى الواحة",
			facility=None,
			customer_address_display="<p>Billing Street 9</p>",
			mobile_no="0551234567",
			email="cafe@example.com",
		)
		facility = frappe._dict(street="الشارع الأول", district="حي العزيزية", city="المدينة")
		first = _first_party(doc, facility)
		self.assertEqual(set(first), {"name", "address", "commercial_registration", "national_id", "tax_id"})
		self.assertEqual(first["address"], "الشارع الأول, حي العزيزية, المدينة")
		self.assertEqual(first["name"], "مقهى الواحة")
		self.assertEqual(_first_party(doc, frappe._dict())["address"], "")

	def test_the_second_party_has_no_address_email_or_phone(self):
		doc = frappe._dict(company="_Test Company", company_address_display="<p>Company Street 1</p>")
		company = frappe._dict(
			name="_Test Company",
			company_name="شركة اختبار",
			tax_id="300987654300003",
			email="info@example.com",
			phone_no="0112345678",
		)
		second = _second_party(doc, company)
		self.assertEqual(
			set(second),
			{"name", "commercial_registration", "tax_id", "mwan", "municipal", "qualification"},
		)
		self.assertEqual((second["name"], second["tax_id"]), ("شركة اختبار", "300987654300003"))

	def test_the_page_shows_no_contact_or_address_label_but_still_its_names_and_numbers(self):
		quotation = frappe.new_doc(
			"Service Quotation",
			transaction_date=nowdate(),
			customer_name="مقهى الواحة",
			company="_Test Company",
		)
		html = frappe.render_template(FORMAT.read_text(encoding="utf-8"), {"doc": quotation})
		for label in CONTACT_LABELS:
			self.assertNotIn(label, html, label)
		for kept in ("الطرف الأول", "الطرف الثاني", "الرقم الضريبي", "بيانات المستثمر", "سجل تجاري"):
			self.assertIn(kept, html, kept)
