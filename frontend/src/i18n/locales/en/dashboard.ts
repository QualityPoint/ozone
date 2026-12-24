export default {
	logout: "Log out",
	save: "Save",
	saved: "Your changes are saved.",
	cancel: "Cancel",
	edit: "Edit",
	/** Between the parts of a line (city, region, postcode). */
	separator: ", ",
	/** The record pages' grid or list switch (ViewSwitch.vue). */
	view: { label: "View", grid: "Grid", list: "List" },
	/** A record page whose filters match nothing (NoMatches.vue). */
	filters: { none: "Nothing matches these filters.", clear: "Clear filters" },
	loadFailed: "The data couldn't be loaded. Refresh the page and try again.",
	errors: {
		notPermitted: "You don't have access to this record.",
		generic: "Couldn't save. Try again.",
	},
	/** Tab titles of the dashboard's pages. */
	titles: {
		overview: "My dashboard — Ozone",
		profile: "My details — Ozone",
		facilities: "Facilities — Ozone",
		notLinked: "Your account is being linked — Ozone",
		establishment: "Establishment — Ozone",
		requests: "Service requests — Ozone",
		quotations: "Quotations — Ozone",
		contracts: "Contracts — Ozone",
	},
	/** The menu (config/site.ts: dashboardPages). */
	nav: {
		label: "Dashboard pages",
		overview: "Overview",
		profile: "My details",
		establishment: "Establishment",
		facilities: "Facilities",
		requests: "Service requests",
		quotations: "Quotations",
		contracts: "Contracts",
		/** The record pages' and the account pages' eyebrows; the menu titles the account's. */
		groups: {
			operations: "Operations",
			account: "Account",
		},
		/** The menu's steps, and what a new account reads under them (utils/journey.ts). */
		journey: "Your journey with Ozone",
		/** The button at the sidebar's foot. */
		collapse: "Collapse",
		expand: "Expand",
		startHere: "Start here",
		afterFacility: "After adding a facility",
		/** Ozone's contacts at the menu's foot. */
		help: {
			title: "Need help?",
			whatsapp: "WhatsApp",
			call: "Call",
			email: "Email",
		},
	},
	/** The account's stage: the party it belongs to (ozone/producer.py). */
	stage: {
		Lead: "Prospect",
		Customer: "Customer",
	},
	overview: {
		intro: {
			Lead: "Your dashboard with Ozone: add your facilities, request services, and follow quotations through to a contract.",
			Customer:
				"Your dashboard with Ozone: your facilities, requests, quotations and contracts in one place.",
		},
		counts: {
			facilities: "Facilities",
			requests: "Service requests",
			quotations: "Quotations",
			contracts: "Contracts",
		},
		newRequest: "Request a service",
		addFacility: "Add a facility",
		/** The stages of the journey with nothing in them yet. */
		empty: {
			facilities: "Add your first facility",
			requests: "No requests yet",
			quotations: "No quotation awaits your answer",
			contracts: "No contracts yet",
		},
		/** What waits for the producer (ozone/portal/overview.py: next_steps), by kind. */
		next: {
			label: "Your next step",
			more: "Also waiting for you",
			open: "Open",
			pay: "Pay to have your contract take effect",
			transfer_review: "Your bank transfer is under review",
			sign: "Sign your contract",
			contract: "Answer your contract",
			revisedContract: "Answer your revised contract",
			quotation: "Answer your quotation",
			revised: "Answer your revised quotation",
			clarification: "Ozone's team asked you a question",
			facility: "Add your first facility",
			facilityHint: "Register your facility, then request services for it.",
			request: "Request your first service",
			requestHint:
				"Ask for a service at your facility. Ozone's team reviews it and prepares the quotation.",
			upToDate: "You're up to date",
			upToDateHint:
				"Nothing waits for you right now. Request a service whenever you need one.",
		},
		contracts: "Your contracts",
		allContracts: "All contracts",
		activity: "Recent activity",
		noActivity:
			"Nothing yet. What Ozone's team does on your requests, quotations and contracts shows here.",
	},
	notLinked: {
		title: "Your account is being linked",
		body: "You're logged in, but your account isn't linked to your facility yet. Contact Ozone to link it, then refresh the page.",
	},
	profile: {
		picture: "Picture",
		pictureChange: "Change picture",
		pictureRemove: "Remove",
		pictureHint: "A JPG or PNG image.",
		pictureFailed: "The picture couldn't be uploaded. Try another image.",
		intro:
			"How to reach you, the party your account belongs to, and its addresses.",
		account: "My account",
		firstName: "First name",
		lastName: "Last name",
		mobile: "Mobile number",
		party: "Party",
		partyNote:
			"Ozone keeps the party's name and legal details. Contact them for any change.",
		addresses: "Addresses",
		addAddress: "Add an address",
		noAddresses: "No addresses yet.",
		addressType: "Address type",
		/** Frappe's Address types the dashboard offers (ozone/portal/profile.py: ADDRESS_TYPES). */
		types: {
			Billing: "Billing",
			Office: "Office",
			Shipping: "Collection",
			Warehouse: "Warehouse",
		},
		line1: "Address",
		line2: "More details",
		city: "City",
		state: "Region",
		pincode: "Postcode",
	},
	facilities: {
		columns: {
			facility: "Facility",
			activity: "Activity",
			location: "Location",
			actions: "Actions",
		},
		intro:
			"Your facilities: each one's activity and location, from which its waste is estimated.",
		add: "Add a facility",
		addTitle: "New facility",
		editTitle: "Edit facility",
		none: "No facilities yet.",
		name: "Facility name",
		isic: "Activity (ISIC)",
		isicSearch: "Type the activity's code or name",
		isicPick: "Choose the activity from the list.",
		isicNone: "No matching activity.",
		location: "Location on Google Maps",
		locationHint:
			"Paste the place's link, a Plus Code, the address or the coordinates.",
		pinned: "Pinned on the map",
		address: "Address",
		street: "Street",
		buildingNo: "Building number",
		secondaryNo: "Additional number",
		region: "Region",
		regionLevels: {
			Region: "Region",
			City: "City",
			Municipality: "Municipality",
			District: "District",
		},
		regionSearch: "Type its name",
		regionNone: "Nothing matches.",
		regionPick: "Choose it from the list.",
		district: "District",
		city: "City",
		pincode: "Postcode",
		country: "Country",
		map: "Pin on the map",
		mapHint:
			"Click the map to drop the pin, or drag it. Pasting a location above also places it.",
		pinRequired: "Pin the facility's location.",
		addressDocument: "Address document",
		addressDocumentHint:
			"Your national address certificate, as a PDF or an image.",
		addressDocumentRequired: "Upload the address document.",
		documentType: "Document",
		documentPick: "Choose the document",
		documentNumber: "Number",
		issueDate: "Issue date",
		expiryDate: "Expiry date",
		file: "Document file",
		fileUpload: "Upload the file",
		fileUploaded: "File uploaded",
		fileRequired: "Upload the document.",
		firstStep:
			"Start by registering your facility: its activity, address and location. Once it's saved, you can request services for it.",
		firstSaved: "Your facility is saved. Next step:",
		requestService: "Request a service",
		activity: "Activity",
		activityNone: "Nothing yet for this facility.",
		activityKinds: {
			requests: "Service requests",
			quotations: "Quotations",
			contracts: "Contracts",
			operation_orders: "Operation orders",
		},
	},
	establishment: {
		intro:
			"Your establishment as Ozone knows it. You can keep its industry, market segment and website up to date.",
		details: "Details",
		name: "Name",
		customerType: "Type",
		customerGroup: "Group",
		territory: "Territory",
		readOnlyNote:
			"Ozone keeps the name, type, group and territory. Contact them for any change.",
		industry: "Industry",
		marketSegment: "Market segment",
		website: "Website",
		pick: "Choose…",
	},
	notifications: {
		title: "Notifications",
		unread: "Unread notifications",
		none: "Nothing new. You'll be told here when Ozone's team acts on your requests, quotations and contracts.",
		markAll: "Mark all read",
	},
	contracts: {
		columns: {
			contract: "Contract",
			amount: "Amount",
			status: "Status",
			actions: "Actions",
		},
		paymentDetails: "Payment details",
		intro:
			"Your contracts with Ozone: each follows a quotation you accepted, or Ozone's team offers it to you directly for your answer, with its service, facility, period and amount.",
		none: "No contracts yet. A contract follows a quotation you accept: see",
		preparing: "Contract being prepared",
		details: "Quotation details",
		/** A contract Ozone's team offers (ozone/portal/contracts.py: _offer; Mockup 13): its card and its answer. */
		offer: {
			amount: "Amount",
			period: "Period",
			renews: "Renews",
			show: "Offer and conversation",
			decide: "Your answer",
			decideHint:
				"Accept the contract, ask Ozone's team to revise it, or reject it.",
			accept: "Accept",
			revise: "Ask for a revision",
			reject: "Reject",
			acceptConfirm: "Accept this contract for",
			questionMark: "?",
			acceptNext: "Ozone's team then issues it, and you pay and sign it here.",
			reviseLabel: "What should Ozone's team change?",
			reviseHint:
				"Required. Ozone's team reads it and sends you a revised contract.",
			reviseSend: "Send the request",
			rejectTitle: "Reject the contract",
			rejectLabel: "Why do you reject it?",
			rejectHint:
				"Rejecting is final: to go on later, you raise a new request.",
			/** Where the contract stands (utils/quotation: quotationNotice); a date follows answerBy and expiredOn. */
			notices: {
				revised:
					"Ozone's team revised this contract as you asked: their message is in the conversation below.",
				answerBy: "Answer it by",
				revisionRequested:
					"You asked for a revision. Ozone's team is revising the contract and will send it to you again.",
				accepted:
					"You accepted this contract. Ozone's team issues it next; you'll pay and sign it here.",
				/** rejected, or expiredOn + date + expiredAfter, then the link newRequest and fullStop */
				rejected: "You rejected this contract. It is final: to go on,",
				expiredOn: "This contract expired on",
				expiredAfter: "before you answered. To go on,",
				newRequest: "raise a new request",
				fullStop: ".",
			},
		},
		/** The contract as it prints, and the producer's signature on it (ozone/portal/contracts.py). */
		document: {
			view: "View contract",
			title: "Contract",
			close: "Close",
			print: "Print",
			printHint:
				"Print the contract, or save it as a PDF from the print dialog.",
			loading: "Loading the contract…",
			failed: "The contract couldn't be loaded. Try again.",
		},
		sign: {
			action: "Review and sign",
			title: "Sign your contract",
			intro:
				"Read the contract above. Signing it accepts its terms, and the contract takes effect as Ozone issued it.",
			consent: "I have read the contract and agree to its terms.",
			name: "Your full name",
			pad: "Your signature",
			padHint: "Sign inside the box with your finger or the mouse.",
			clear: "Clear",
			submit: "Sign the contract",
			signing: "Signing…",
			failed: "The contract couldn't be signed. Try again.",
			done: "Your contract is signed.",
			signedBy: "Signed by",
			waiting: "Waiting for your signature",
		},
		/** A contract Awaiting Payment, and the report of a bank transfer (ozone/portal/contracts.py: _payment). */
		payment: {
			title: "Before your contract takes effect",
			required: "Required",
			received: "Received",
			toPay: "To pay",
			report: "Report a bank transfer",
			sendTo: "Send the transfer to",
			bank: {
				bank: "Bank",
				accountName: "Account name",
				iban: "IBAN",
				reference: "Write as reference",
			},
			transferWhat: "Transfer what is still to pay,",
			thenTell: ", then tell us below.",
			tellUs: "Tell us about your transfer",
			number: "Transfer number",
			date: "Transfer date",
			amount: "Amount transferred",
			receipt: "Transfer receipt",
			checkHint:
				"Ozone's team checks the transfer in the bank before your contract takes effect.",
			send: "Send",
			cancel: "Cancel",
			errors: {
				number: "Enter the transfer's number.",
				date: "Enter the transfer's date.",
				amount: "Enter the amount transferred.",
				receipt: "Upload the transfer's receipt.",
			},
			transferNo: "Transfer No.",
			underReview:
				"Your bank transfer is under review: Ozone's team is checking it in the bank.",
			refused: "Ozone's team couldn't accept your bank transfer.",
			reason: "Ozone's reason",
			receivedNotice:
				"Your payment is received: your contract takes effect once you sign it.",
			payOnline: "Pay online",
			payFailed:
				"The payment page couldn't be opened. Try again, or report a bank transfer.",
		},
	},
	quotations: {
		columns: {
			quotation: "Quotation",
			amount: "Amount",
			status: "Status",
			actions: "Actions",
		},
		intro:
			"Your requests that Ozone's team has turned into a quotation: what you'd pay, how your waste is collected, and the waste calculation. Accept each one, ask for a revision, or reject it.",
		none: "No quotations yet. They appear here once Ozone's team quotes one of your",
		view: "Quotation",
		preparing: "Ozone's team is preparing your quotation.",
		/** Under a request that ended with its quotation; its status follows, in brackets. */
		keptAfterEnd: "Kept here after the request ended",
		/** A submitted quotation: read only, opening its contract (CON-P021 rule 3, CON-Q131; Mockup 14 Board 4). */
		submitted: {
			becameContract: "This quotation became contract",
			preparingContract:
				"You accepted it: Ozone's team is preparing your contract.",
		},
		/** By status without its spaces (utils/quotation: statusKey). */
		status: {
			Open: "Awaiting your answer",
			RevisionRequested: "Revision requested",
			Revised: "Revised: awaiting your answer",
			Accepted: "Accepted",
			Rejected: "Rejected",
			Expired: "Expired",
			Contract: "Contracted",
		},
		amount: "Amount to pay",
		net: "Service",
		discount: "Discount",
		validTill: "Valid until",
		from: "From",
		/**
		 * Counted words, by plural form (Intl.PluralRules): "one" and "two" are whole phrases, the
		 * others follow the number ("3 months"). English uses only "one" and "other".
		 */
		durations: {
			Day: {
				one: "1 day",
				two: "2 days",
				few: "days",
				many: "days",
				other: "days",
			},
			Week: {
				one: "1 week",
				two: "2 weeks",
				few: "weeks",
				many: "weeks",
				other: "weeks",
			},
			Month: {
				one: "1 month",
				two: "2 months",
				few: "months",
				many: "months",
				other: "months",
			},
			Year: {
				one: "1 year",
				two: "2 years",
				few: "years",
				many: "years",
				other: "years",
			},
		},
		collection: "Collection",
		times: {
			one: "once",
			two: "twice",
			few: "times",
			many: "times",
			other: "times",
		},
		/** "a day" for one; else "every" + the number + "days". */
		every: "every",
		periods: {
			Day: {
				one: "a day",
				two: "every 2 days",
				few: "days",
				many: "days",
				other: "days",
			},
			Week: {
				one: "a week",
				two: "every 2 weeks",
				few: "weeks",
				many: "weeks",
				other: "weeks",
			},
			Month: {
				one: "a month",
				two: "every 2 months",
				few: "months",
				many: "months",
				other: "months",
			},
			Year: {
				one: "a year",
				two: "every 2 years",
				few: "years",
				many: "years",
				other: "years",
			},
		},
		containers: "Container at your facility",
		report: "Waste calculation report",
		decide: "Your answer",
		decideHint:
			"Accept the quotation, ask Ozone's team to revise it, or reject it.",
		accept: "Accept",
		revise: "Ask for a revision",
		reject: "Reject",
		acceptConfirm: "Accept this quotation for",
		questionMark: "?",
		/** The box an answer with a message opens: its title, label, hint and button. */
		reviseLabel: "What should Ozone's team change?",
		reviseHint:
			"Required. Ozone's team reads it and sends you a revised quotation.",
		reviseSend: "Send the request",
		rejectTitle: "Reject the quotation",
		rejectLabel: "Why do you reject it?",
		rejectHint: "Rejecting is final: to go on later, you raise a new request.",
		/** Where the quotation stands (utils/quotation: quotationNotice); a date follows answerBy and expiredOn. */
		notices: {
			revised:
				"Ozone's team revised this quotation as you asked: their message is in the conversation below.",
			answerBy: "Answer it by",
			revisionRequested:
				"You asked for a revision. Ozone's team is revising the quotation and will send it to you again.",
			accepted:
				"You accepted this quotation. Ozone's team will prepare the contract.",
			/** rejected, or expiredOn + date + expiredAfter, then the link newRequest and fullStop */
			rejected: "You rejected this quotation. It is final: to go on,",
			expiredOn: "This quotation expired on",
			expiredAfter: "before you answered. To go on,",
			newRequest: "raise a new request",
			fullStop: ".",
		},
		reason: "Your reason",
		conversation: "Conversation with Ozone's team",
	},
	requests: {
		document: "Required document",
		documentHint:
			"This service requires one of these documents, with its number and file. It's kept with the facility, so it isn't asked for again.",
		documentOnFile: "On file with the facility",
		intro:
			"Ask for a service at one of your facilities and follow your requests. Ozone's team reviews each one and prepares the quotation.",
		add: "New request",
		addTitle: "New service request",
		none: "No requests yet.",
		filters: "Filter",
		all: "All",
		facility: "Facility",
		facilityPick: "Choose the facility",
		service: "Service",
		servicePick: "Choose the service",
		status: "Status",
		measure: "Measured by",
		measurement: "Size",
		startDate: "Start date",
		endDate: "End date",
		endBeforeStart: "The end date comes before the start date.",
		endBeforeMinimum:
			"The end date comes before the service's minimum period ends.",
		duration: "Duration",
		durationUom: "Unit",
		license: "License",
		licenseStatus: "License status",
		licenseNo: "License number",
		licenseDocument: "License document",
		submit: "Send the request",
		sent: "Your request is sent. Ozone's team will review it.",
		editTitle: "Change the request",
		/** A request is sent once saved, and changed until a quotation follows it (CON-P014, Mockup 16). */
		submitHint:
			"Ozone's team reviews your request. You can still change it, or withdraw it, until a quotation follows it.",
		change: "Change",
		keptAsSent:
			"The facility and the service stay as sent: for another facility or service, raise a new request.",
		changed: "Your changes are saved. Ozone's team sees them on your request.",
		clarify:
			"Ozone's team needs a clarification. Change the request if needed, then send your clarification below: a note is optional.",
		saveAndClarify: "Save and send clarification",
		saveChanges: "Save changes",
		changesSaved:
			"Your changes are saved. Send your clarification when you're ready.",
		clarified:
			"Your clarification is sent. Ozone's team will review your request.",
		conversation: "Conversation with Ozone's team",
		answerOptional: "Your answer (optional)",
		withdraw: "Withdraw",
		withdrawTitle: "Withdraw the request",
		withdrawLabel: "Why do you withdraw it?",
		withdrawRequired: "Write your reason: Ozone's team reads it.",
		withdrawHint:
			"Withdrawing is final: to go on later, you raise a new request.",
		keepIt: "Keep it",
		withdrawn: "Your request is withdrawn.",
		withdrewIt: "You withdrew it",
		rejectedByTeam: "Rejected by Ozone's team",
		final: "It is final: to go on,",
		raiseNew: "raise a new request",
		fullStop: ".",
		comments: "Comments",
		answerOzone: "Answer Ozone",
		columns: {
			request: "Request",
			requested: "Requested on",
			status: "Status",
			actions: "Actions",
		},
		/** A request that moved on: read only, opening what it became (CON-P021 rule 2, Mockup 14 Boards 1-3). */
		moved: {
			readOnly: "Read only",
			details: "Details",
			openQuotation: "Open quotation",
			openContract: "Open contract",
			becameQuotation: "This request became quotation",
			becameContract: "This request became contract",
			on: "on",
			followQuotation: "It can no longer change: follow it in the quotation.",
			followContract: "It can no longer change: follow it in the contract.",
			preparing:
				"Ozone's team is preparing its quotation: it can no longer change.",
			period: "Period",
		},
		loading: "Loading…",
		noComments: "No comments yet.",
		team: "Ozone's team",
		you: "You",
		answer: "Your answer",
		send: "Send",
		sendClarification: "Send clarification",
		attach: "Attach files",
		uploading: "Uploading…",
		removeFile: "Remove",
		created: "Requested on",
		noFacilities:
			"Add a facility first: every request is for one of your facilities.",
		wholeNumber: "Enter a whole number.",
		positive: "Enter a number above zero.",
		wastes: "Wastes",
		wastesHint:
			"Each waste type's default wastes stay on the request; add any others your facility produces.",
		wastesHintOpen:
			"Each waste type starts with its default wastes: remove any your facility doesn't produce, and add others.",
		wasteRequired: "Keep at least one waste.",
		defaultWaste: "Default",
		addWaste: "Add a waste",
		wastePick: "Choose a waste",
	},
}
