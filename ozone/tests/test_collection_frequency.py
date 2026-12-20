"""A set's collection frequency is a link to naqel's Collection Frequency (naqel CON-P024, task CON-S043): the portal's
quotation and the printed contract read its count and period from the master, so they say what they said before."""

import frappe
from frappe.tests import IntegrationTestCase
from naqel.utils.collection_frequency import frequency_for

from ozone.contract_print import _frequency, _rows
from ozone.portal.quotations import _collection


class TestCollectionFrequency(IntegrationTestCase):
	def test_the_portal_quotation_gets_the_frequencys_values(self):
		row = frappe._dict(collection_frequency=frequency_for(2, 1, "Week"), collection_mechanism=None)
		collection = _collection(row)
		self.assertEqual(
			(collection["count"], collection["period_count"], collection["period_uom"]), (2, 1, "Week")
		)

	def test_a_set_without_a_frequency_is_once_a_day(self):
		collection = _collection(frappe._dict(collection_mechanism=None))
		self.assertEqual(
			(collection["count"], collection["period_count"], collection["period_uom"]), (1, 1, "Day")
		)

	def test_the_printed_contract_says_the_frequency_of_each_containers_set(self):
		doc = frappe._dict(
			collections=[frappe._dict(waste_type="", collection_frequency=frequency_for(2, 1, "Week"))],
			containers=[frappe._dict(waste_type="", container_type="Bin", container_count=3, amount=10)],
			facility_uom=None,
		)
		doc.get = lambda key, default=None: doc[key] if key in doc else default
		[row] = _rows(doc, frappe._dict())
		self.assertEqual(row["frequency"], _frequency(2, 1, "Week"))
