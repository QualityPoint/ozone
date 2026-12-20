"""Grid or list on the portal's record pages (CON-P021 rules 5-7, task CON-S033), kept per user and page."""

import frappe

from ozone.api.portal import save_view as save_view_api
from ozone.portal.views import PAGES, get_views, save_view
from ozone.tests.utils import PORTAL_USER, PortalTestCase, add_portal_user

OTHER_USER = "ozone.producer2@example.com"


class TestViews(PortalTestCase):
	def setUp(self):
		super().setUp()
		add_portal_user(OTHER_USER)
		# User Settings live in the cache, outside the test's rollback
		self.addCleanup(self.forget_settings)
		self.forget_settings()

	def forget_settings(self):
		for user in (PORTAL_USER, OTHER_USER):
			for doctype in PAGES.values():
				frappe.cache.hdel("_user_settings", f"{doctype}::{user}")

	def test_a_user_who_never_chose_sees_a_grid(self):
		self.as_portal_user()
		self.assertEqual(get_views(), dict.fromkeys(PAGES, "grid"))

	def test_a_choice_is_one_pages_and_one_users(self):
		self.as_portal_user()
		self.assertEqual(save_view("contracts", "list")["contracts"], "list")
		# Read afresh, as on another browser
		self.assertEqual(get_views(), {**dict.fromkeys(PAGES, "grid"), "contracts": "list"})
		frappe.set_user(OTHER_USER)
		self.assertEqual(get_views(), dict.fromkeys(PAGES, "grid"))

	def test_an_unknown_page_or_view_is_refused(self):
		self.as_portal_user()
		for page, view in (("invoices", "list"), ("requests", "table")):
			with self.assertRaises(frappe.ValidationError):
				save_view(page, view)

	def test_save_view_is_a_post(self):
		self.assertEqual(tuple(frappe.allowed_http_methods_for_whitelisted_func[save_view_api]), ("POST",))
