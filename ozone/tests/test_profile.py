"""The producer's language saved on its User (CON-Q120, task CON-S027): Frappe then speaks it to the signed-in client
everywhere, Moyasar's checkout and the page after paying included."""

import frappe
from frappe.translate import get_user_lang

from ozone.api import portal
from ozone.portal.profile import set_language
from ozone.tests.utils import PORTAL_USER, PortalTestCase


class TestProfileLanguage(PortalTestCase):
	def test_the_portals_language_is_frappes_for_the_client(self):
		self.as_portal_user()
		for lang in ("en", "ar"):
			self.assertEqual(set_language(self.producer, lang), {"language": lang})
			self.assertEqual(frappe.db.get_value("User", PORTAL_USER, "language"), lang)
			# What Frappe reads for a signed-in user, through the document cache the save clears
			self.assertEqual(get_user_lang(PORTAL_USER), lang)

	def test_only_the_sites_languages(self):
		self.as_portal_user()
		with self.assertRaisesRegex(frappe.ValidationError, "site's languages"):
			set_language(self.producer, "fr")

	def test_set_language_is_a_post(self):
		self.assertEqual(
			tuple(frappe.allowed_http_methods_for_whitelisted_func[portal.set_language]), ("POST",)
		)
