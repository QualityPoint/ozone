/**
 * The producer dashboard's API (ozone/api/portal.py). The server scopes every answer to the
 * logged-in producer: nothing here names a party (docs/producer_dashboard/api.md).
 */
import type { Producer } from "@/services/auth"
import { getMethod, postMethod } from "@/services/http"
import type { LocaleCode } from "@/types"
import type { DurationUom } from "@/utils/duration"

export interface Overview {
	producer: Producer
	counts: {
		facilities: number
		service_requests: number
		quotations: number
		contracts: number
	}
	/** What waits for the producer, the most pressing first (ozone/portal/overview.py). */
	next_steps: NextStep[]
	/** The latest record of each stage of the journey; null before the first. */
	stages: Record<
		"facilities" | "requests" | "quotations" | "contracts",
		Stage | null
	>
	/** The latest contracts, as get_contracts lists them. */
	contracts: ContractEntry[]
	/** Grid or list on each record page (CON-P021). */
	views: Record<RecordPage, RecordView>
}

/** The pages whose records show in a grid or a list (ozone/portal/views.py). */
export type RecordPage = "requests" | "quotations" | "contracts" | "facilities"
export type RecordView = "grid" | "list"

export type NextStepKind =
	| "sign"
	| "pay"
	| "transfer_review"
	| "contract"
	| "revisedContract"
	| "quotation"
	| "revised"
	| "clarification"
	| "facility"
	| "request"

export interface NextStep {
	kind: NextStepKind
	/** The dashboard page it is done on. */
	section: "contracts" | "quotations" | "requests" | "facilities"
	/** The record, with its service and facility; none for a first facility or request. */
	name?: string
	title?: string
	facility?: string
	/** A contract or quotation to answer, or what a contract still asks to be paid. */
	amount?: number
	currency?: string
}

export interface Stage {
	title: string
	detail: string | null
	/** None for a facility, and for a contract the team still prepares. */
	status_label?: string | null
	status_color?: string | null
}

export interface Address {
	name: string
	address_type: string
	address_line1: string
	address_line2: string | null
	city: string
	state: string | null
	pincode: string | null
	country: string
}

/** An address as the form edits it: a new one has no name. */
export type AddressInput = Partial<
	Record<Exclude<keyof Address, "country">, string>
>

export interface Profile {
	/** The login: shown, never changed here. */
	email: string
	/** The user's picture (ozone/portal/profile.py: update_avatar). */
	user_image: string | null
	first_name: string
	last_name: string | null
	mobile_no: string | null
	party: Pick<Producer, "doctype" | "title">
	addresses: Address[]
	/** The address types to pick from (Frappe's Address options the dashboard offers). */
	address_types: string[]
}

export type ProfileInput = Pick<
	Profile,
	"first_name" | "last_name" | "mobile_no"
>

/** One of the facility's credentials (commercial registration, licenses). */
export interface Credential {
	credential_type: "Government ID" | "Service License"
	document_type: string
	document_number: string
	/** The uploaded document's URL. */
	credential: string | null
	issue_date: string | null
	expiry_date: string | null
	/** From the document type, set by the server. */
	has_expiry_date?: 0 | 1
	/** Held by several facilities of the producer, as the 700 Number (naqel's CON-P012 rule 6). */
	shared_by_facilities?: 0 | 1
}

/** The facility's own address: hawya requires a street, city and country. */
export interface FacilityAddress {
	street: string
	building_no: string
	secondary_no: string
	district: string
	city: string
	pincode: string
	country: string
}

export interface Facility
	extends Partial<Record<keyof FacilityAddress, string | null>> {
	name: string
	facility_name: string
	isic_classification: string
	isic_title: string | null
	/** The region it is in (Naqel Settings' division or below), and its name. */
	region: string | null
	region_title: string | null
	latitude: number | null
	longitude: number | null
	google_maps_location: string | null
	/** The uploaded address document's URL. */
	address_document: string | null
	credentials: Credential[]
}

export interface FacilityInput extends FacilityAddress {
	name?: string
	facility_name: string
	isic_classification: string
	/** Picked from search_regions when Naqel Settings requires a region. */
	region: string
	google_maps_location: string
	/** A pin dropped on the form's map (used when no Google Maps value is pasted). */
	latitude?: number | null
	longitude?: number | null
	/** An uploaded file's URL (FileField), or the one it has. */
	address_document: string | null
}

/** A region the facility may be in: its name, the regions above it (nearest first) and the address parts it fills. */
export interface RegionOption {
	value: string
	label: string
	within: string[]
	city?: string
	district?: string
}

/** A credential document type the producer may pick (its flags come from the server). */
export interface DocumentType {
	credential_type: Credential["credential_type"]
	document_type: string
	label: string
	has_expiry_date: 0 | 1
	shared_by_facilities: 0 | 1
}

export interface FacilitySettings {
	requires_region: boolean
	/** The level the region is picked at (Region Division level: District, City…), or null. */
	region_level: string | null
	/** Naqel Settings' facility rules (naqel.utils.facility_rules). */
	requires_pin: boolean
	requires_address_document: boolean
	map: { latitude: number; longitude: number; zoom: number }
	country: string | null
}

export interface Option {
	value: string
	label: string
}

export interface Establishment {
	doctype: "Lead" | "Customer"
	title: string
	/** Read-only: kept by the transporter. */
	company_name?: string | null
	customer_type?: string | null
	customer_group?: string | null
	territory: string | null
	/** What the producer may change. */
	industry: string | null
	market_segment: string | null
	website: string | null
	options: { industry: Option[]; market_segment: Option[] }
}

export type EstablishmentInput = Pick<
	Establishment,
	"industry" | "market_segment" | "website"
>

/** A request's life: Open once saved, Ozone's team's to review; it ends Withdrawn, Rejected or Expired, or moves on to
 *  its quotation and contract (naqel's request_status, CON-P014). */
export type RequestStatus =
	| "Open"
	| "Require Clarification"
	| "Clarified"
	| "Quotation"
	| "Contract"
	| "Withdrawn"
	| "Rejected"
	| "Expired"

/** A quotation Ozone's team has sent: Open, or Revised when sent again (waiting for the producer's answer), then its
 *  answer; Expired once its Valid Till passes unanswered; Contract once its contract is submitted (naqel's
 *  CLIENT_STATUSES). */
export type QuotationStatus =
	| "Open"
	| "Revision Requested"
	| "Revised"
	| "Accepted"
	| "Rejected"
	| "Expired"
	| "Contract"

export interface QuotationSummary {
	name: string
	status: QuotationStatus
	status_label: string
	/** The status's colour in its DocType's states (utils/status: statusBadge). */
	status_color: string
	grand_total: number
	currency: string
	valid_till: string | null
	/** It waits for the producer's answer: Open or Revised, within its Valid Till (quotations.awaits_answer). */
	can_decide: boolean
	/** A Rejected quotation's reason, the producer's or recorded on its behalf; null otherwise. */
	reason: string | null
	transaction_date: string
	/** Submitted: it stays, read only, opening its contract (CON-P021 rule 3, task CON-S032). */
	read_only: boolean
	/** The contract it became, once issued; null otherwise. */
	contract: string | null
	contract_date: string | null
	/** Submitted, its contract not made yet: Ozone's team is preparing it (CON-Q131). */
	preparing: boolean
}

/** What a moved-on request became, which it opens: its contract once issued, else its quotation (requests._became). */
export interface Became {
	doctype: "Service Quotation" | "Service Contract"
	name: string
	date: string | null
}

export interface QuotationCollection {
	waste_type: string
	mechanism: string
	description: string
	count: number
	period_count: number
	period_uom: "Day" | "Week" | "Month" | "Year"
	/** Only when the collection deploys a container at the facility. */
	container: {
		container_type: string
		count: number
		image: string | null
	} | null
}

export interface QuotationDetail {
	name: string
	status: QuotationStatus
	status_label: string
	/** The status's colour in its DocType's states (utils/status: statusBadge). */
	status_color: string
	service_request: string
	service_title: string
	facility_title: string
	transaction_date: string
	valid_till: string | null
	period: {
		start_date: string | null
		end_date: string | null
		duration: number | null
		duration_uom: string | null
	}
	/** How each container line is collected. */
	collections: QuotationCollection[]
	amounts: {
		currency: string
		net_total: number
		taxes: { description: string; amount: number }[]
		discount: number
		grand_total: number
		rounded_total: number
		in_words: string | null
	}
	/** The waste calculation report (HTML, from naqel's template). */
	report: string
	can_decide: boolean
	/** Always false: the producer reads a quotation's comments; its answer's message is the one it adds. */
	can_reply: boolean
	/** A Rejected quotation's reason, the producer's or recorded on its behalf; null otherwise. */
	reason: string | null
	comments: RequestComment[]
	/** Submitted: read only, with the contract it became or being prepared (CON-P021 rule 3, task CON-S032). */
	read_only: boolean
	contract: string | null
	contract_date: string | null
	preparing: boolean
}

export interface ServiceRequest {
	name: string
	service_type: string
	service_title: string
	facility: string
	facility_title: string
	status: RequestStatus
	status_label: string
	/** The status's colour in its DocType's states (utils/status: statusBadge). */
	status_color: string
	start_date: string | null
	creation: string
	/** The quotations Ozone's team has sent for it, newest first. */
	quotations: QuotationSummary[]
	/** The producer may change it: Open, Require Clarification or Clarified (naqel's EDITABLE). */
	can_edit: boolean
	/** The producer may withdraw it: before any quotation or contract follows (naqel's TRANSITIONS). */
	can_withdraw: boolean
	/** Why it was Withdrawn (the producer's reason) or Rejected (Ozone's team's): naqel's Status Reason. */
	status_reason: string | null
	/** A quotation or contract followed it, or it ended through its quotation: the producer only reads it
	 *  (CON-P021 rule 2, task CON-S032). */
	read_only: boolean
	/** What it opens; null while Ozone's team prepares its quotation, and for one not moved on. */
	became: Became | null
}

export interface RequestOptions {
	service_types: (Option & { image: string | null })[]
	facilities: Option[]
	statuses: Option[]
}

/** A unit a request is measured in; a composite one is measured part by part. */
export interface MeasureUnit extends Option {
	whole_number: 0 | 1
	composite: 0 | 1
	parts: (Option & { whole_number: 0 | 1 })[]
}

/** A waste type of the request's Service Setup: its default wastes stay on the request (the
 * server keeps them); the producer may add others of the type. */
export interface RequestWasteType {
	waste_type: string
	label: string
	percentage: number
	defaults: Option[]
	wastes: Option[]
}

export interface RequestForm {
	/** The Service Setup the request resolves (the service and the facility's activity). */
	service_setup: string
	/** The default wastes stay (the Service doesn't allow removing them); else they can be removed. */
	defaults_locked: boolean
	uoms: MeasureUnit[]
	waste_types: RequestWasteType[]
	/** The documents the service requires (one of them), and the facility's one already on file. */
	documents: {
		required: DocumentType[]
		on_file: {
			credential_type: string
			document_type: string
			label: string
			document_number: string
			expiry_date: string | null
		} | null
	}
	/** Not for a Milestone-Based service (naqel.utils.service_term). */
	has_end_date: 0 | 1
	/** A Duration-Based service's minimum period: the end date defaults to it, and can't come before it. */
	minimum_period: { count: number; uom: DurationUom } | null
	duration_uoms: Option[]
	grants_license: 0 | 1
	license_statuses: Option[]
}

export interface RequestInput {
	/** The request being changed (Open, Require Clarification or Clarified); none for a new request, Open once saved. */
	name?: string
	/** Send the clarification once a request in Require Clarification is saved: it is then Clarified. */
	clarify?: boolean
	facility: string
	service_type: string
	facility_uom: string
	facility_measurement?: number | null
	facility_uoms?: { uom: string; uom_value: number }[]
	start_date: string
	/** When the service has one; naqel works out the duration and its unit from the dates. */
	end_date?: string | null
	license_status?: string
	license_no?: string
	license_document?: string | null
	/** The wastes added to each waste type (its defaults are kept by the server). */
	waste_types?: { waste_type: string; wastes: string[] }[]
	/** The required document, when the facility has none on file: saved with the facility. */
	document?: Credential
}

export interface RequestComment {
	name: string
	text: string
	/** Written by Ozone's team (else by the producer). */
	from_team: boolean
	creation: string
	/** The files it carries that the producer may open. */
	attachments: { name: string; url: string }[]
}

export interface RequestDetail {
	name: string
	status: RequestStatus
	status_label: string
	/** The status's colour in its DocType's states (utils/status: statusBadge). */
	status_color: string
	service_title: string
	facility_title: string
	/** Why it was Withdrawn or Rejected: naqel's Status Reason. */
	status_reason: string | null
	can_edit: boolean
	can_withdraw: boolean
	can_reply: boolean
	read_only: boolean
	became: Became | null
	/** What it asks for, read only and in the producer's language (Mockup 14 Board 3). */
	summary: {
		start_date: string | null
		end_date: string | null
		measurement: { uom: string; value: number }[]
		wastes: { waste_type: string; wastes: string[] }[]
	}
	values: {
		facility: string
		service_type: string
		facility_uom: string | null
		facility_measurement: number | null
		facility_uoms: { uom: string; uom_value: number }[]
		start_date: string | null
		end_date: string | null
		license_status: string | null
		license_no: string | null
		license_document: string | null
		waste_types: { waste_type: string; wastes: string[] }[]
	}
	comments: RequestComment[]
	/** How many more files the record takes (its DocType's Max Attachments); null: no limit. */
	attachments_left: number | null
}

export interface ActivityRecord {
	name: string
	status: string
	status_label: string
	/** The status's colour in its DocType's states (utils/status: statusBadge). */
	status_color: string
}

export interface FacilityActivity {
	requests: ServiceRequest[]
	quotations: (ActivityRecord & {
		transaction_date: string
		grand_total: number
		currency: string
	})[]
	contracts: (ActivityRecord & { contract_date: string })[]
	operation_orders: (ActivityRecord & { service_type: string })[]
}

export interface Activity {
	name: string
	code: string
	title: string
}

const API = "ozone.api.portal"

export function getOverview(): Promise<Overview> {
	return getMethod(`${API}.get_overview`)
}

export function getProfile(): Promise<Profile> {
	return getMethod(`${API}.get_profile`)
}

export function updateProfile(data: ProfileInput): Promise<Profile> {
	return postMethod(`${API}.update_profile`, { data })
}

export function saveAddress(
	data: AddressInput,
): Promise<{ name: string; addresses: Address[] }> {
	return postMethod(`${API}.save_address`, { data })
}

/** Keeps the user's choice for one page. */
export function saveView(
	page: RecordPage,
	view: RecordView,
): Promise<Record<RecordPage, RecordView>> {
	return postMethod(`${API}.save_view`, { page, view })
}

export function getFacilities(): Promise<Facility[]> {
	return getMethod(`${API}.get_facilities`)
}

export function saveFacility(
	data: FacilityInput,
): Promise<{ name: string; facilities: Facility[] }> {
	return postMethod(`${API}.save_facility`, { data })
}

export function searchRegions(txt: string): Promise<RegionOption[]> {
	return getMethod(`${API}.search_regions`, { txt })
}

/** The region a pin falls in, if the facility may be in it. */
export function regionAt(
	latitude: number,
	longitude: number,
): Promise<RegionOption | null> {
	return getMethod(`${API}.region_at`, {
		latitude: String(latitude),
		longitude: String(longitude),
	})
}

export function searchIsic(txt: string): Promise<Activity[]> {
	return getMethod(`${API}.search_isic`, { txt })
}

export function updateAvatar(fileUrl: string | null): Promise<Profile> {
	return postMethod(`${API}.update_avatar`, { file_url: fileUrl })
}

/** The portal's language, saved on the producer's User: Frappe speaks it to them everywhere (CON-Q120). */
export function setLanguage(
	lang: LocaleCode,
): Promise<{ language: LocaleCode }> {
	return postMethod(`${API}.set_language`, { lang }, { quiet: true })
}

export function getEstablishment(): Promise<Establishment> {
	return getMethod(`${API}.get_establishment`)
}

export function updateEstablishment(
	data: EstablishmentInput,
): Promise<Establishment> {
	return postMethod(`${API}.update_establishment`, { data })
}

export function getFacilitySettings(): Promise<FacilitySettings> {
	return getMethod(`${API}.get_facility_settings`)
}

export function getServiceRequests(
	filters: Partial<Record<"facility" | "service_type" | "status", string>> = {},
): Promise<ServiceRequest[]> {
	return getMethod(`${API}.get_service_requests`, {
		filters: JSON.stringify(filters),
	})
}

export function getRequestOptions(): Promise<RequestOptions> {
	return getMethod(`${API}.get_request_options`)
}

/** What the Quotations and Contracts pages filter by (ozone/portal/filters.py), labels translated. */
export interface FilterOptions {
	facilities: Option[]
	quotation_statuses: Option[]
	contract_statuses: Option[]
}

export function getFilterOptions(): Promise<FilterOptions> {
	return getMethod(`${API}.get_filter_options`)
}

/** `name`: the request being changed (it doesn't count as the facility's open request for the service). */
export function getRequestForm(
	facility: string,
	serviceType: string,
	name?: string | null,
): Promise<RequestForm> {
	return getMethod(`${API}.get_request_form`, {
		facility,
		service_type: serviceType,
		...(name ? { name } : {}),
	})
}

/** A new request, Open once saved and sent to Ozone's team, or a change to one (`name`). */
export function saveServiceRequest(
	data: RequestInput,
): Promise<{ name: string; requests: ServiceRequest[] }> {
	return postMethod(`${API}.save_service_request`, { data })
}

export function getServiceRequest(name: string): Promise<RequestDetail> {
	return getMethod(`${API}.get_service_request`, { name })
}

/** The producer's answer to the team's clarification, which makes the request Clarified; the note and `files` (the
 *  URLs of files the producer uploaded for it, uploadFile) are optional. The request as it is then. */
export function clarifyRequest(
	name: string,
	text = "",
	files: string[] = [],
): Promise<RequestDetail> {
	return postMethod(`${API}.clarify_request`, { name, text, files })
}

/** The producer withdraws a request, with its reason (required by naqel). Its list after it. */
export function withdrawServiceRequest(
	name: string,
	reason: string,
): Promise<{ name: string; requests: ServiceRequest[] }> {
	return postMethod(`${API}.withdraw_service_request`, { name, reason })
}

export function getFacilityActivity(
	facility: string,
): Promise<FacilityActivity> {
	return getMethod(`${API}.get_facility_activity`, { facility })
}

/** A submitted quotation and the contract that follows it (none while the team prepares it), or a contract of
 *  the Customer's made without one of its quotations (`quotation` null). */
export interface ContractEntry {
	quotation: string | null
	service_title: string
	/** Empty for a contract that follows no quotation or request. */
	facility: string
	facility_title: string
	amount: number
	currency: string
	start_date: string | null
	/** None for a service without one. */
	end_date: string | null
	contract: {
		name: string
		status: string
		status_label: string
		/** The status's colour in its DocType's states (utils/status: statusBadge). */
		status_color: string
		contract_date: string | null
		/** Issued and waiting for the producer's signature (Unsigned). */
		can_sign: boolean
		/** Who signed it and when, once signed. */
		signed: { signee: string | null; signed_on: string | null } | false
		/** While it is Awaiting Payment (Mockup 11 Boards 1 to 3); null otherwise. */
		payment: ContractPayment | null
		/** What its Service requires is paid, and only the signature is missing. */
		payment_received: boolean
		/** Offered to the client, a draft it answers (Mockup 13; task CON-S020); null once issued. */
		offer: ContractOffer | null
	} | null
}

/** A contract offered to the client: its answer is open while `can_decide` (Open or Revised, within its Valid Till). */
export interface ContractOffer {
	can_decide: boolean
	valid_till: string | null
	/** The contract it renews, for "Renews …" (CON-P023). */
	renewal_of: string | null
	/** A Rejected one's reason, the client's or recorded on its behalf. */
	reason: string | null
}

/** A bank transfer reported for a contract: under review, or refused. */
export interface ReportedTransfer {
	number: string | null
	date: string | null
	amount: number | null
	currency: string | null
}

/** What a contract Awaiting Payment asks, and where to transfer it (naqel's transfer.bank_details). */
export interface ContractPayment {
	required: number
	received: number
	to_pay: number
	currency: string
	/** The company's bank account to transfer to; null: no transfer offered. */
	bank: {
		bank: string
		account_name: string
		iban: string
		reference: string
	} | null
	/** The reported transfer Ozone's team checks. */
	under_review: ReportedTransfer | null
	/** The last one refused, with Ozone's reason; none while one is under review. */
	refused: (ReportedTransfer & { reason: string }) | null
	/** Pay Online is offered: a checkout can be given and no transfer is under review (CON-S027). */
	can_pay_online: boolean
}

/** The submitted quotations and the contracts that follow them (not Draft or Cancelled ones). */
export function getContracts(): Promise<ContractEntry[]> {
	return getMethod(`${API}.get_contracts`)
}

/** One of the producer's notifications: what Ozone's team did on one of its records, and the page it opens in. */
export interface Notification {
	name: string
	subject: string
	doctype: string
	docname: string
	section: "quotations" | "requests" | "contracts"
	read: boolean
	creation: string
}

export interface Notifications {
	unread: number
	items: Notification[]
}

export function getNotifications(): Promise<Notifications> {
	return getMethod(`${API}.get_notifications`)
}

/** Mark the given notifications read, or all of them. */
export function markNotificationsRead(
	names?: string[],
): Promise<Notifications> {
	return postMethod(
		`${API}.mark_notifications_read`,
		names ? { names: JSON.stringify(names) } : {},
	)
}

/** The contract as it prints (its letter head, terms and collection plan). */
export function getContractPrint(name: string): Promise<{ html: string }> {
	return getMethod(`${API}.get_contract_print`, { name })
}

/** Sign an issued contract: the signee's name and the drawn signature (a PNG data URL). The contracts again. */
export function signContract(
	name: string,
	signee: string,
	signature: string,
): Promise<ContractEntry[]> {
	return postMethod(`${API}.sign_contract`, { name, signee, signature })
}

/** Report a bank transfer for a contract Awaiting Payment: its number, date and amount, and the receipt uploaded
 *  (uploadFile's URL). The contracts again. */
export function reportTransfer(
	name: string,
	transfer: { number: string; date: string; amount: number; file_url: string },
): Promise<ContractEntry[]> {
	return postMethod(`${API}.report_transfer`, { name, ...transfer })
}

/** The Moyasar checkout of a contract Awaiting Payment, when Pay Online is offered: its address, on this site. */
export function payOnline(name: string): Promise<{ url: string }> {
	return postMethod(`${API}.pay_online`, { name })
}

/** The requests that have turned into a quotation, each with the quotations sent for it. */
export function getQuotations(): Promise<ServiceRequest[]> {
	return getMethod(`${API}.get_quotations`)
}

export function getQuotation(name: string): Promise<QuotationDetail> {
	return getMethod(`${API}.get_quotation`, { name })
}

/** The producer's answers to an Open or Revised quotation (naqel's CLIENT_DECISIONS). */
export type QuotationDecision = "Accepted" | "Revision Requested" | "Rejected"

/** Answer an Open or Revised quotation; a revision request and a rejection carry a message, which naqel requires. */
export function decideQuotation(
	name: string,
	decision: QuotationDecision,
	comment: string,
): Promise<QuotationDetail> {
	return postMethod(`${API}.decide_quotation`, { name, decision, comment })
}

/** Answer a contract offered to the client (naqel's CLIENT_DECISIONS, as a quotation's); the contracts again. */
export function decideContract(
	name: string,
	decision: QuotationDecision,
	comment: string,
): Promise<ContractEntry[]> {
	return postMethod(`${API}.decide_contract`, { name, decision, comment })
}

/** An offered contract's conversation and status, as its card refreshes them. */
export function getContractThread(name: string): Promise<QuotationThread> {
	return getMethod(`${API}.get_contract_thread`, { name })
}

/** A quotation's conversation and status, as its panel refreshes them. */
export interface QuotationThread {
	status: QuotationStatus
	can_reply: boolean
	comments: RequestComment[]
}

export function getQuotationThread(name: string): Promise<QuotationThread> {
	return getMethod(`${API}.get_quotation_thread`, { name })
}
