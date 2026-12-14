"""What the portal tests share: a producer over naqel's bare CRM rows (naqel/tests/crm.py), whose records belong to
its Customer, and a test case that rolls each test back."""

import frappe
from frappe.tests import IntegrationTestCase
from naqel.tests.crm import CUSTOMER
from naqel.tests.users import make_user

PORTAL_USER = "ozone.producer@example.com"
DESK_USER = "ozone.desk@example.com"


def producer() -> frappe._dict:
	"""The producer ozone.producer.get_producer resolves for a portal user of the Customer."""
	return frappe._dict(doctype="Customer", name=CUSTOMER, title=CUSTOMER, parties=[("Customer", CUSTOMER)])


def add_portal_user(user: str = PORTAL_USER) -> str:
	"""A website user in the Customer's Portal Users, whom its alerts go to (producer.party_users)."""
	make_user(user)
	customer = frappe.get_doc("Customer", CUSTOMER)
	if user not in {row.user for row in customer.portal_users}:
		customer.append("portal_users", {"user": user}).db_insert()
	return user


class PortalTestCase(IntegrationTestCase):
	"""Each test rolled back, and run under the portal user, as the portal's endpoints are."""

	def setUp(self):
		super().setUp()
		frappe.db.savepoint("ozone_portal_test")
		self.addCleanup(frappe.db.rollback, save_point="ozone_portal_test")
		self.addCleanup(frappe.set_user, "Administrator")
		self.producer = producer()
		add_portal_user()
		make_user(DESK_USER, "Sales User")

	def as_portal_user(self):
		frappe.set_user(PORTAL_USER)
