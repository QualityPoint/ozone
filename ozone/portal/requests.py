"""The producer's service requests: the list, the form to raise one for a facility, and what each
facility has led to (docs/producer_dashboard/api.md).

A request is a Draft the producer can change until it sends it; then it is Open, the transporter's sales
team's. It is never submitted: naqel works it by status (naqel.utils.request_status). The team may ask for
clarification, which the producer answers in the request's comments, before making its quotation. The
producer gives what only it knows: the facility, the service, its size in
the Service Setup's unit, the wastes of each waste type (the setup's defaults stay; others may be
added), when the service starts and for how long, and the license it holds when the service grants
one. The Service Setup and the activity come from the facility and the service
(ServiceRequest.before_validate)."""

import frappe
from frappe import _
from frappe.query_builder import Criterion
from frappe.utils import add_days, cint, cstr, flt, getdate
from naqel.naqel.doctype.waste_type.waste_type import get_wastes
from naqel.naqel_calculator.doctype.waste_calculator.waste_calculator import (
	WASTE_SEP,
	default_wastes_locked,
	find_service_setup,
	get_allowed_facility_uoms,
	get_facility_uom_hierarchy,
	parse_waste_items,
)
from naqel.naqel_contracting.doctype.service_request.service_request import (
	open_request,
)
from naqel.utils.registration import (
	facility_document,
	registration_documents,
	set_registration_document,
)
from naqel.utils.request_status import (
	CLARIFIED,
	CONTRACT,
	DRAFT,
	EDITABLE,
	EXPIRED,
	OPEN,
	QUOTATION,
	REQUIRE_CLARIFICATION,
	TRANSITIONS,
	WITHDRAWN,
	change_status,
)
from naqel.utils.service_term import (
	DURATION_BASED,
	has_end_date,
)

from ozone.portal import comments, own_doc, pick, status_color
from ozone.portal.contracts import issued_contracts
from ozone.portal.facilities import (
	_document_types,
	document,
)
from ozone.producer import main_party, owned_names

REQUEST_FIELDS = (
	"facility",
	"service_type",
	"facility_uom",
	"facility_measurement",
	"start_date",
	"end_date",
	"license_status",
	"license_no",
	"license_document",
)
DURATION_UOMS = ("Day", "Month", "Year")
LICENSE_STATUSES = ("New Issue", "Renewal")


# A request that has turned into a quotation is on the Quotations page too (portal/quotations.py: get_quotations)
QUOTED = QUOTATION
# Moved on: a quotation or a contract follows it, so the producer only reads it, and opens what it became
MOVED_ON = (QUOTATION, CONTRACT)


def get_service_requests(producer: frappe._dict, filters: dict | None = None) -> list[dict]:
	"""The producer's requests, newest first, optionally for one facility, service or status: every one, whatever became
	of it (CON-P021 rule 1, task CON-S032; it replaces CON-Q091's "each ending listed once"). Each with the client's
	moves its status allows (naqel's EDITABLE and TRANSITIONS), the reason it was Withdrawn or Rejected, naqel's Status
	Reason (CON-Q089), never a comment; and, once it moved on or ended through its quotation, `read_only` and
	`became`, the quotation or contract it opens (rule 2)."""
	from ozone.portal.quotations import request_quotations

	conditions = {"name": ["in", owned_names("Service Request", producer) or [""]]}
	for field in ("facility", "service_type", "status"):
		if (filters or {}).get(field):
			conditions[field] = filters[field]
	requests = frappe.get_all(
		"Service Request",
		filters=conditions,
		fields=["name", "service_type", "facility", "status", "status_reason", "start_date", "creation"],
		order_by="creation desc",
	)
	services = _labels("Waste Service", [r.service_type for r in requests], "service_name")
	facilities = _labels("Facility", [r.facility for r in requests], "facility_name")

	quotations = request_quotations(producer, [r.name for r in requests])
	# The contracts that follow a request straight away (its Service allows it), with no quotation
	contracted = issued_contracts(
		"Service Request", [r.name for r in requests if r.status == CONTRACT] or [""]
	)
	for request in requests:
		# The quotations Ozone's team has sent for it
		request.quotations = quotations.get(request.name, [])
		request.service_title = _(services.get(request.service_type) or request.service_type or "")
		request.facility_title = facilities.get(request.facility) or request.facility
		request.status_label = _(request.status)
		request.status_color = status_color("Service Request", request.status)
		request.update(_moves(request.status))
		request.update(_became(request, contracted.get(request.name)))
	return requests


def get_request_options(producer: frappe._dict) -> dict:
	"""What the list filters by and the form picks from: services, the producer's facilities, statuses."""
	statuses = frappe.get_meta("Service Request").get_field("status").options.split("\n")
	return {
		"service_types": [
			{"value": row.name, "label": _(row.service_name or row.name), "image": row.image}
			for row in frappe.get_all(
				"Waste Service", fields=["name", "service_name", "image"], order_by="service_name"
			)
		],
		"facilities": [
			{"value": row.name, "label": row.facility_name}
			for row in frappe.get_all(
				"Facility",
				filters={"name": ["in", owned_names("Facility", producer) or [""]]},
				fields=["name", "facility_name"],
				order_by="facility_name",
			)
		],
		"statuses": [
			{"value": status, "label": _(status)}
			# Every status a request can have, those that moved on too (CON-P021 rule 4)
			for status in statuses
			if status
		],
	}


def get_request_form(
	producer: frappe._dict, facility: str, service_type: str, name: str | None = None
) -> dict:
	"""How a request for this service at this facility is measured, and what else it asks for. The
	Service Setup is the one the request itself will resolve (the service and the facility's activity):
	its units, and its waste types with their default wastes."""
	site = own_doc("Facility", facility, producer)
	service = _service(service_type)
	# One open request at a time for a facility and a service (naqel's ServiceRequest.validate_one_open_request):
	# said as soon as both are chosen. `name` is the Draft being changed.
	if other := open_request(site.name, service.name, exclude=name):
		frappe.throw(
			_(
				"This facility already has a request for this service ({0}). You can raise another once it ends: withdrawn, rejected or expired, or under contract."
			).format(other)
		)
	configuration = _service_setup(service_type, site)
	uoms = []
	for name in get_allowed_facility_uoms(configuration):
		uom = frappe.db.get_value(
			"Facility UOM", name, ["must_be_whole_number", "is_composite_uom"], as_dict=True
		)
		if not uom:
			continue
		uoms.append(
			{
				"value": name,
				"label": _(name),
				"whole_number": uom.must_be_whole_number or 0,
				"composite": uom.is_composite_uom or 0,
				# A composite unit is measured part by part (e.g. floors, then rooms).
				"parts": [
					{
						"value": part["uom"],
						"label": _(part["uom"]),
						"whole_number": part["must_be_whole_number"],
					}
					for part in get_facility_uom_hierarchy(name)
				]
				if uom.is_composite_uom
				else [],
			}
		)
	return {
		"service_setup": configuration,
		"uoms": uoms,
		"waste_types": _waste_types(configuration),
		# Whether the setup's default wastes stay (the Service's Allow Removing Default Wastes is off)
		"defaults_locked": default_wastes_locked(service.name),
		"documents": _documents(site.name, service_type),
		# Whether the service has an end date (naqel.utils.service_term), and a Duration-Based one's minimum
		# period, which the form's end date defaults to (naqel checks it on save)
		"has_end_date": cint(has_end_date(service.service_term)),
		"minimum_period": {"count": cint(service.minimum_duration), "uom": service.minimum_duration_uom}
		if service.service_term == DURATION_BASED and cint(service.minimum_duration)
		else None,
		"duration_uoms": [{"value": uom, "label": _(uom)} for uom in DURATION_UOMS],
		"grants_license": service.grants_license or 0,
		"license_statuses": [{"value": status, "label": _(status)} for status in LICENSE_STATUSES],
	}


def save_service_request(producer: frappe._dict, data: dict) -> dict:
	"""A Draft request from the producer's party for one of its facilities: a new one, or a change to one of
	its requests still edited (`name`: a Draft, or one in Require Clarification, whose facility and service naqel
	keeps as sent; CON-P004 rule 12). With `submit`, a Draft is then sent: Open, the sales team's to review, and no
	longer the producer's to change. With `clarify`, a request in Require Clarification is then Clarified, a note
	optional (rule 4; task CON-S010)."""
	values = pick(data, REQUEST_FIELDS)
	site = own_doc("Facility", values.get("facility"), producer)
	service = _service(values.get("service_type"))
	configuration = _service_setup(values.get("service_type"), site)
	for field in ("start_date", "end_date"):
		values[field] = getdate(values.get(field)) if values.get(field) else None

	request = _editable(data["name"], producer) if data.get("name") else frappe.new_doc("Service Request")
	request.update(values)
	# The party the facility belongs to (a Customer before a Lead, as the Facility decides), which the
	# request's own check requires; a facility of a Lead converted before its links carried over
	# still belongs to the Lead. own_doc has made sure it is one of the producer's parties.
	site.set_party_from_links()
	request.request_from, request.party = (
		(site.party_type, site.party) if site.party else main_party(producer)
	)

	# The producer gives the dates: the start, and the end when the service has one. naqel keeps them to the
	# service's term (an end at its minimum period at the earliest) and works out the duration and its unit
	# from them (ServiceRequest: set_term_dates, set_duration_from_dates, validate_term_dates).
	if not request.start_date:
		frappe.throw(_("Give the date the service starts."))

	if not service.grants_license:
		request.license_status = request.license_no = request.license_document = None
	elif request.license_status not in LICENSE_STATUSES:
		frappe.throw(_("Say whether this is a new license or a renewal."))
	elif request.license_status != "Renewal":
		# A new issue has no number or document yet.
		request.license_no = request.license_document = None
	elif request.license_document and not frappe.db.exists(
		"File", {"file_url": request.license_document, "owner": frappe.session.user}
	):
		frappe.throw(_("Upload the document first."), frappe.PermissionError)

	# The document the service requires, kept with the facility (its credentials), not the request: given
	# once, it answers every later request that needs it
	required = registration_documents(service.name)
	if required and not facility_document(site.name, service.name):
		if not data.get("document"):
			frappe.throw(
				_(
					"This service requires one of these documents: {0}. Choose it, give its number and upload it."
				).format(", ".join(_(row.document_type) for row in required))
			)
		kept = {row.credential for row in site.get("credentials") if row.credential}
		set_registration_document(site, service.name, document(data["document"], kept))
		site.save(ignore_permissions=True)

	# Each waste type's wastes as the producer chose them; the Service Request keeps the setup's defaults
	# unless the service allows removing them, and starts a waste type not sent from its defaults
	# (ServiceRequest.set_waste_types). Every waste must be of its type, and each type needs one
	# (check_wastes).
	chosen_wastes = {
		cstr(row.get("waste_type")): [cstr(name) for name in row.get("wastes") or []]
		for row in data.get("waste_types") or []
	}
	request.set(
		"waste_types",
		[
			{"waste_type": row["waste_type"], "waste_item": WASTE_SEP.join(chosen_wastes[row["waste_type"]])}
			for row in _waste_types(configuration)
			if row["waste_type"] in chosen_wastes
		],
	)

	request.set(
		"facility_uoms",
		[
			{"uom": cstr(part.get("uom")), "uom_value": flt(part.get("uom_value"))}
			for part in data.get("facility_uoms") or []
		],
	)
	request.flags.ignore_permissions = True
	request.save()
	if data.get("submit"):
		# Sent by status, never submitted (naqel's request_status, CON-P004 rule 2; task CON-S003)
		change_status(request, OPEN, client=True)
	elif data.get("clarify"):
		change_status(request, CLARIFIED, client=True)
	return {"name": request.name, "requests": get_service_requests(producer)}


def get_service_request(producer: frappe._dict, name: str) -> dict:
	"""One of the producer's requests: what it asks for (to change it while it is edited), the moves its status
	allows, its Status Reason and its comments with the sales team; and, once it moved on, what it became (_became)."""
	from ozone.portal.quotations import request_quotations

	request = own_doc("Service Request", name, producer)
	moved = frappe._dict(
		status=request.status, quotations=request_quotations(producer, [request.name]).get(request.name, [])
	)
	direct = issued_contracts("Service Request", [request.name]).get(request.name)
	return {
		**_became(moved, direct),
		"name": request.name,
		"status": request.status,
		"status_label": _(request.status),
		"status_color": status_color("Service Request", request.status),
		"status_reason": request.status_reason,
		**_moves(request.status),
		"service_title": _(
			frappe.db.get_value("Waste Service", request.service_type, "service_name") or request.service_type
		),
		"facility_title": frappe.db.get_value("Facility", request.facility, "facility_name")
		or request.facility,
		"can_reply": request.status == REQUIRE_CLARIFICATION,
		"values": {
			**{field: request.get(field) for field in REQUEST_FIELDS},
			"facility_uoms": [{"uom": row.uom, "uom_value": row.uom_value} for row in request.facility_uoms],
			# Each waste type's wastes, as chosen (defaults included)
			"waste_types": [
				{"waste_type": row.waste_type, "wastes": parse_waste_items(row.waste_item)}
				for row in request.waste_types
			],
		},
		# What a moved-on request shows opened, read only, in the producer's language (Mockup 14 Board 3; task CON-S032)
		"summary": {
			"start_date": request.start_date,
			"end_date": request.end_date if has_end_date(request.service_term) else None,
			"measurement": [{"uom": _(row.uom), "value": flt(row.uom_value)} for row in request.facility_uoms]
			or (
				[{"uom": _(request.facility_uom), "value": flt(request.facility_measurement)}]
				if request.facility_uom
				else []
			),
			"wastes": [
				{
					"waste_type": _(row.waste_type),
					"wastes": [_(waste) for waste in parse_waste_items(row.waste_item)],
				}
				for row in request.waste_types
			],
		},
		"comments": comments.thread(request),
		"attachments_left": comments.attachments_left(request),
	}


def submit_service_request(producer: frappe._dict, name: str) -> dict:
	"""Send one of the producer's drafts to the sales team: Open, and no longer the producer's to change. Its
	checks run again (ServiceRequest.validate); naqel's change_status decides the move (CON-P004 rule 2)."""
	request = own_doc("Service Request", name, producer)
	if request.status != DRAFT:
		frappe.throw(_("This request has been sent; it can't be changed."))
	change_status(request, OPEN, client=True)
	return {"name": request.name, "requests": get_service_requests(producer)}


def clarify_request(
	producer: frappe._dict, name: str, text: str | None = None, files: list[str] | None = None
) -> dict:
	"""The producer's answer to the clarification the sales team asked: its text and the files it uploaded
	for it, in the request's comments (the Desk shows them in its timeline), both optional (CON-P004 rule 4; task
	CON-S010). Sending it makes the request Clarified, for the team to ask again or quote it (naqel's change_status).
	The request as get_service_request reads it."""
	request = own_doc("Service Request", name, producer)
	if request.status != REQUIRE_CLARIFICATION:
		frappe.throw(_("You can write here while the request requires clarification."))
	if cstr(text).strip() or files:
		comments.post(request, text, files)
	change_status(request, CLARIFIED, client=True)
	return get_service_request(producer, name)


def withdraw_service_request(producer: frappe._dict, name: str, reason: str | None = None) -> dict:
	"""The producer withdraws one of its requests, with its reason, which Ozone's team reads: naqel's change_status
	requires it, keeps it as the request's Status Reason and a comment under the producer, and refuses once a
	quotation or a contract follows (CON-P004 rules 5, 8; CON-Q089; task CON-S010). The producer's list after it."""
	request = own_doc("Service Request", name, producer)
	change_status(request, WITHDRAWN, reason, client=True)
	return {"name": request.name, "requests": get_service_requests(producer)}


def get_facility_activity(producer: frappe._dict, facility: str) -> dict:
	"""What a facility has led to: its requests, the quotations made for it, the contracts that
	followed, and its operation orders. Only the producer's own records."""
	own_doc("Facility", facility, producer)
	requests = get_service_requests(producer, {"facility": facility})
	quotation = frappe.qb.DocType("Service Quotation")
	quotations = (
		frappe.qb.from_(quotation)
		.select(
			quotation.name,
			quotation.status,
			quotation.transaction_date,
			quotation.grand_total,
			quotation.currency,
		)
		.where(quotation.facility == facility)
		.where(quotation.docstatus < 2)
		.where(
			Criterion.any(
				(quotation.quotation_to == party_type) & (quotation.party_name == party)
				for party_type, party in producer.parties
			)
		)
		.orderby(quotation.creation, order=frappe.qb.desc)
		.run(as_dict=True)
	)
	customers = [party for party_type, party in producer.parties if party_type == "Customer"]
	# The contracts that follow the facility's quotations, or its requests straight away
	contracts = sorted(
		(
			contract
			for document_type, names in (
				("Service Quotation", [q.name for q in quotations]),
				("Service Request", [r.name for r in requests]),
			)
			if names and customers
			for contract in frappe.get_all(
				"Service Contract",
				filters={
					"document_type": document_type,
					"document_name": ["in", names],
					"customer": ["in", customers],
					"docstatus": ["<", 2],
				},
				fields=["name", "status", "contract_date", "creation"],
			)
		),
		key=lambda contract: contract.creation,
		reverse=True,
	)
	orders = (
		frappe.get_all(
			"Operation Order",
			filters={"facility": facility, "customer": ["in", customers], "docstatus": ["<", 2]},
			fields=["name", "status", "service_type"],
			order_by="creation desc",
		)
		if customers
		else []
	)
	for doctype, rows in (
		("Service Quotation", quotations),
		("Service Contract", contracts),
		("Operation Order", orders),
	):
		for row in rows:
			row.status_label = _(row.status)
			row.status_color = status_color(doctype, row.status)
	return {
		"requests": requests,
		"quotations": quotations,
		"contracts": contracts,
		"operation_orders": orders,
	}


def _editable(name: str, producer: frappe._dict):
	"""One of the producer's requests it may still change: a Draft, or one in Require Clarification (naqel's
	EDITABLE, CON-P004 rule 12)."""
	request = own_doc("Service Request", name, producer)
	if request.status not in EDITABLE:
		frappe.throw(_("This request has been sent; it can't be changed."))
	return request


def _moves(status: str) -> dict:
	"""What the producer may do to a request in this status: change it (naqel's EDITABLE) and withdraw it (naqel's
	TRANSITIONS: never once a quotation or a contract follows; CON-P004 rules 5, 8, 12)."""
	return {"can_edit": status in EDITABLE, "can_withdraw": status in TRANSITIONS[WITHDRAWN]}


def _became(request: frappe._dict, direct_contract=None) -> dict:
	"""A request a quotation or contract followed, or that ended through its quotation, is read only on the portal and
	opens what it became (CON-P021 rule 2, task CON-S032): `became` is {doctype, name, date}, its contract when one is
	issued (straight from the request, or from its quotation), else its newest quotation; None while Ozone's team
	prepares the quotation. `request.quotations` is request_quotations', newest first."""
	from ozone.portal.quotations import ended_with_quotation

	read_only = request.status in MOVED_ON or ended_with_quotation(request)
	became = None
	if read_only:
		quotation = request.quotations[0] if request.quotations else None
		if direct_contract:
			became = {
				"doctype": "Service Contract",
				"name": direct_contract.name,
				"date": direct_contract.contract_date,
			}
		elif quotation and quotation["contract"]:
			became = {
				"doctype": "Service Contract",
				"name": quotation["contract"],
				"date": quotation["contract_date"],
			}
		elif quotation:
			became = {
				"doctype": "Service Quotation",
				"name": quotation["name"],
				"date": quotation["transaction_date"],
			}
	return {"read_only": read_only, "became": became}


def _service_setup(service_type: str, site) -> str:
	"""The Service Setup a request for this service at this facility resolves (the general one, else
	the nearest up the activity's ISIC tree), or a refusal: the service isn't offered for it yet."""
	configuration = site.isic_classification and find_service_setup(site.isic_classification, service_type)[0]
	if not configuration:
		frappe.throw(_("This service isn't available for your facility's activity yet."))
	return configuration


def _waste_types(configuration: str) -> list[dict]:
	"""The setup's waste types: each with its share, its default wastes (they start every request, and stay
	unless the service allows removing them) and the wastes the producer may pick (those of the type and its
	sub-types)."""
	out = []
	for dist in frappe.get_all(
		"Waste Distribution",
		filters={"parent": configuration, "parenttype": "Service Setup"},
		fields=["waste_type", "distribution_percentage", "default_waste_item"],
		order_by="idx",
	):
		out.append(
			{
				"waste_type": dist.waste_type,
				"label": _(dist.waste_type),
				"percentage": flt(dist.distribution_percentage),
				"defaults": [
					{"value": name, "label": _(name)} for name in parse_waste_items(dist.default_waste_item)
				],
				"wastes": [{"value": name, "label": _(name)} for name in get_wastes(dist.waste_type)],
			}
		)
	return out


def _documents(facility: str, service_type: str) -> dict:
	"""The documents the service requires (Service → Registration Documents), and the facility's one that
	answers them already, if any: then the form only shows it."""
	required = registration_documents(service_type)
	on_file = facility_document(facility, service_type) if required else None
	return {
		"required": _document_types([(row.credential_type, row.document_type) for row in required]),
		"on_file": on_file
		and {
			"credential_type": on_file.credential_type,
			"document_type": on_file.document_type,
			"label": _(on_file.document_type),
			"document_number": on_file.document_number,
			"expiry_date": on_file.expiry_date,
		},
	}


def _service(service_type: str | None) -> frappe._dict:
	service = service_type and frappe.db.get_value(
		"Waste Service",
		service_type,
		["name", "grants_license", "service_term", "minimum_duration", "minimum_duration_uom"],
		as_dict=True,
	)
	if not service:
		frappe.throw(_("Choose a service from the list."))
	return service


def _labels(doctype: str, names: list[str | None], field: str) -> dict[str, str]:
	names = [name for name in set(names) if name]
	if not names:
		return {}
	return dict(
		frappe.get_all(doctype, filters={"name": ["in", names]}, fields=["name", field], as_list=True)
	)
