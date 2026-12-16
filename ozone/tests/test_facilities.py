"""The producer's facilities on the portal without annexes, with the address document (task CON-S025; naqel's
CON-P012 rules 4, 17, 18): a facility saves as one site, one without the address document is refused while Naqel
Settings requires it, the form's rules are Naqel Settings', and a request carries no annexes.

naqel's Facility reads its rules from Naqel Settings (naqel.utils.facility_rules); they are patched for the saves, so
each test saves a facility for what it tests alone. The region policy is naqel's own and is left out
(Facility.apply_region_settings), as naqel's Facility tests do."""

from unittest.mock import patch

import frappe
from naqel.naqel_contracting.doctype.facility.facility import Facility
from naqel.naqel_contracting.doctype.service_request.service_request import ServiceRequest
from naqel.tests.crm import request
from naqel.tests.isic import activity

from ozone.portal.facilities import get_facilities, get_facility_settings, save_facility
from ozone.portal.requests import get_service_request
from ozone.tests.utils import PortalTestCase

COUNTRY = "_Test Ozone Country"
ADDRESS_DOCUMENT = "/private/files/_test_ozone_address.pdf"


def rules(requires_address_document: bool) -> frappe._dict:
	return frappe._dict(requires_pin=False, requires_address_document=requires_address_document, perimeter=0)


class TestFacilities(PortalTestCase):
	def setUp(self):
		super().setUp()
		if not frappe.db.exists("Country", COUNTRY):
			frappe.get_doc({"doctype": "Country", "name": COUNTRY, "country_name": COUNTRY}).db_insert()
		self.isic = activity("نشاط أوزون اختبار", "T56291")
		patcher = patch.object(Facility, "apply_region_settings")
		patcher.start()
		self.addCleanup(patcher.stop)

	def require_address_document(self, required: bool):
		patcher = patch(
			"naqel.naqel_contracting.doctype.facility.facility.facility_rules",
			return_value=rules(required),
		)
		patcher.start()
		self.addCleanup(patcher.stop)

	def uploaded(self) -> str:
		"""The address document as the producer uploads it: a File of the portal user's (own_file). The row's owner
		is the session's user."""
		self.as_portal_user()
		frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "_test_ozone_address.pdf",
				"file_url": ADDRESS_DOCUMENT,
				"is_private": 1,
			}
		).db_insert()
		return ADDRESS_DOCUMENT

	def facility(self, **values) -> dict:
		return {
			"facility_name": f"_Test Ozone Facility {frappe.generate_hash(length=6)}",
			"isic_classification": self.isic,
			"street": "_Test Street",
			"city": "_Test City",
			"country": COUNTRY,
			**values,
		}

	def test_a_facility_saves_flat_with_its_address_document(self):
		self.require_address_document(True)
		document = self.uploaded()
		self.as_portal_user()
		# What the form no longer sends is never set, even when sent
		name = save_facility(
			self.producer, self.facility(address_document=document, is_group=1, parent_facility="x")
		)["name"]
		saved = frappe.db.get_value(
			"Facility", name, ["address_document", "fetched_from_balady"], as_dict=True
		)
		self.assertEqual(saved, {"address_document": document, "fetched_from_balady": 0})
		listed = next(row for row in get_facilities(self.producer) if row.name == name)
		self.assertEqual(listed.address_document, document)
		self.assertNotIn("is_group", listed)
		self.assertNotIn("parent_facility", listed)
		self.assertFalse(frappe.get_meta("Facility").has_field("parent_facility"))

	def test_a_facility_without_its_address_document_is_refused_while_required(self):
		self.require_address_document(True)
		self.as_portal_user()
		with self.assertRaises(frappe.ValidationError):
			save_facility(self.producer, self.facility())

	def test_the_address_document_may_wait_while_not_required(self):
		self.require_address_document(False)
		self.as_portal_user()
		name = save_facility(self.producer, self.facility())["name"]
		self.assertIsNone(frappe.db.get_value("Facility", name, "address_document"))

	def test_another_users_file_is_not_the_address_document(self):
		self.require_address_document(False)
		frappe.get_doc(
			{"doctype": "File", "file_name": "other.pdf", "file_url": "/private/files/_test_other.pdf"}
		).db_insert()
		self.as_portal_user()
		with self.assertRaises(frappe.PermissionError):
			save_facility(self.producer, self.facility(address_document="/private/files/_test_other.pdf"))

	def test_the_form_reads_its_rules_from_naqel_settings(self):
		# Cleared before the rollback, so the next read finds the settings as they were
		self.addCleanup(frappe.clear_document_cache, "Naqel Settings", "Naqel Settings")
		for value in (1, 0):
			frappe.db.set_single_value(
				"Naqel Settings",
				{"requires_pinned_location": value, "require_address_document_upload": value},
			)
			frappe.clear_document_cache("Naqel Settings", "Naqel Settings")
			settings = get_facility_settings()
			self.assertEqual(
				(settings["requires_pin"], settings["requires_address_document"]), (bool(value), bool(value))
			)
		self.assertNotIn("shared_document_types", settings)


class TestRequestWithoutAnnexes(PortalTestCase):
	def setUp(self):
		super().setUp()
		for method in ("set_values", "check_values"):
			patcher = patch.object(ServiceRequest, method)
			patcher.start()
			self.addCleanup(patcher.stop)

	def test_a_request_carries_no_annexes(self):
		name = request(status="Draft")
		self.as_portal_user()
		self.assertNotIn("annexes", get_service_request(self.producer, name)["values"])
		self.assertFalse(frappe.get_meta("Service Request").has_field("annexes"))
