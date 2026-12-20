"""Grid or list on the Requests, Quotations, Contracts and Facilities pages (CON-P021 rules 5-7): each portal
user's choice for each page, kept in Frappe's User Settings (per user and DocType, as the desk keeps a list's last
view; docs/producer_dashboard/api.md)."""

import json

import frappe
from frappe import _
from frappe.model.utils.user_settings import get_user_settings, update_user_settings

# Each page and the DocType its choice is kept under
PAGES = {
	"requests": "Service Request",
	"quotations": "Service Quotation",
	"contracts": "Service Contract",
	"facilities": "Facility",
}
# The first is what a user who never chose sees (rule 6)
VIEWS = ("grid", "list")
SETTING = "portal_view"


def get_views() -> dict[str, str]:
	"""The signed-in user's choice for each page."""
	return {page: _view_of(doctype) for page, doctype in PAGES.items()}


def save_view(page: str, view: str) -> dict[str, str]:
	"""Keeps the user's choice for one page; the others stay as they are."""
	if page not in PAGES or view not in VIEWS:
		frappe.throw(_("Choose grid or list for one of the portal's pages."))
	update_user_settings(PAGES[page], {SETTING: view})
	return get_views()


def _view_of(doctype: str) -> str:
	view = json.loads(get_user_settings(doctype)).get(SETTING)
	return view if view in VIEWS else VIEWS[0]
