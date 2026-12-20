"""What the Requests, Quotations and Contracts pages filter by (CON-P021 rule 4; docs/producer_dashboard/api.md):
the producer's facilities, and every status a record of the page can have (CON-Q137, CON-Q138)."""

import frappe
from frappe import _
from naqel.utils.offer import CLIENT_STATUSES
from naqel.utils.request_status import QUOTATION

from ozone.portal.contracts import HIDDEN_STATUSES
from ozone.producer import owned_names


def get_filter_options(producer: frappe._dict) -> dict:
	"""`{facilities, quotation_statuses, contract_statuses}`, each `[{value, label}]`."""
	contract_statuses = frappe.get_meta("Service Contract").get_field("status").options.split("\n")
	return {
		"facilities": facility_options(producer),
		# A request whose quotation is still being prepared is listed under its own status (CON-Q137)
		"quotation_statuses": status_options([*CLIENT_STATUSES, QUOTATION]),
		"contract_statuses": status_options(
			status for status in contract_statuses if status and status not in HIDDEN_STATUSES
		),
	}


def facility_options(producer: frappe._dict) -> list[dict]:
	"""The producer's facilities, by name."""
	rows = frappe.get_all(
		"Facility",
		filters={"name": ["in", owned_names("Facility", producer) or [""]]},
		fields=["name", "facility_name"],
		order_by="facility_name",
	)
	return [{"value": row.name, "label": row.facility_name} for row in rows]


def status_options(statuses) -> list[dict]:
	return [{"value": status, "label": _(status)} for status in statuses]
