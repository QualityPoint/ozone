"""What the Quotations and Contracts pages filter by (CON-P021 rule 4, task CON-S039)."""

import frappe
from naqel.utils.offer import CLIENT_STATUSES

from ozone.api.portal import get_filter_options as get_filter_options_api
from ozone.portal.contracts import _entry
from ozone.portal.filters import get_filter_options
from ozone.tests.utils import PortalTestCase


def values(options: list[dict]) -> list[str]:
	return [option["value"] for option in options]


class TestFilterOptions(PortalTestCase):
	def test_the_facilities_are_the_producers_own(self):
		mine = frappe.new_doc("Facility")
		mine.facility_name = "Filters Kitchen"
		mine.set_new_name()
		mine.db_insert()
		frappe.get_doc(
			{
				"doctype": "Dynamic Link",
				"parent": mine.name,
				"parenttype": "Facility",
				"parentfield": "links",
				"link_doctype": "Customer",
				"link_name": self.producer.name,
			}
		).db_insert()
		theirs = frappe.new_doc("Facility")
		theirs.facility_name = "Someone Else's Kitchen"
		theirs.set_new_name()
		theirs.db_insert()

		self.as_portal_user()
		facilities = values(get_filter_options(self.producer)["facilities"])
		self.assertIn(mine.name, facilities)
		self.assertNotIn(theirs.name, facilities)

	def test_every_status_a_quotation_record_can_have(self):
		options = get_filter_options(self.producer)
		# A request whose quotation is being prepared is filtered under its own status (CON-Q137)
		self.assertEqual(values(options["quotation_statuses"]), [*CLIENT_STATUSES, "Quotation"])

	def test_no_draft_or_cancelled_contract_status(self):
		statuses = values(get_filter_options(self.producer)["contract_statuses"])
		for status in ("Awaiting Payment", "Unsigned", "Active"):
			self.assertIn(status, statuses)
		for status in ("", "Draft", "Cancelled"):
			self.assertNotIn(status, statuses)

	def test_a_contract_entry_names_its_facility(self):
		entry = dict(
			quotation=None,
			service_type=None,
			amount=0,
			currency=None,
			start_date=None,
			end_date=None,
			service_term=None,
			contract=None,
		)
		self.assertEqual(_entry(facility="FCLT-000001", **entry)["facility"], "FCLT-000001")
		self.assertEqual(_entry(facility=None, **entry)["facility"], "")

	def test_get_filter_options_only_reads(self):
		# Frappe adds QUERY to a GET endpoint (frappe/__init__.py: whitelist)
		methods = frappe.allowed_http_methods_for_whitelisted_func[get_filter_options_api]
		self.assertIn("GET", methods)
		self.assertNotIn("POST", methods)
