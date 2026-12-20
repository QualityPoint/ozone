import { describe, expect, it } from "vitest"

import ar from "../../i18n/locales/ar"
import en from "../../i18n/locales/en"
import {
	isFinal,
	needsMessage,
	noticeKind,
	quotationNotice,
	statusKey,
} from "../quotation"

describe("needsMessage", () => {
	it("needs a message to ask for a revision or to reject, not to accept", () => {
		expect(needsMessage("Revision Requested")).toBe(true)
		expect(needsMessage("Rejected")).toBe(true)
		expect(needsMessage("Accepted")).toBe(false)
	})
})

describe("statusKey", () => {
	it("drops the spaces", () => {
		expect(statusKey("Revision Requested")).toBe("RevisionRequested")
		expect(statusKey("Open")).toBe("Open")
	})

	it("has a label for every status the producer sees, in each language", () => {
		const statuses = [
			"Open",
			"Revision Requested",
			"Revised",
			"Accepted",
			"Rejected",
			"Expired",
			"Contract",
		]
		for (const messages of [en, ar]) {
			const labels = messages.dashboard.quotations.status as Record<
				string,
				string
			>
			for (const status of statuses) {
				expect(labels[statusKey(status)], status).toBeTruthy()
			}
		}
	})
})

describe("quotationNotice", () => {
	it("says where the quotation stands", () => {
		expect(quotationNotice("Revision Requested", false)).toBe(
			"revisionRequested",
		)
		expect(quotationNotice("Accepted", false)).toBe("accepted")
		expect(quotationNotice("Rejected", false)).toBe("rejected")
		expect(quotationNotice("Expired", false)).toBe("expired")
	})

	it("explains a revised quotation while it can be answered", () => {
		expect(quotationNotice("Revised", true)).toBe("revised")
	})

	it("has none for an Open quotation waiting for the answer", () => {
		expect(quotationNotice("Open", true)).toBeNull()
	})

	it("calls one past its Valid Till expired, before naqel marks it", () => {
		expect(quotationNotice("Open", false)).toBe("expired")
		expect(quotationNotice("Revised", false)).toBe("expired")
	})

	it("points to a new request once rejected or expired", () => {
		expect(isFinal("rejected")).toBe(true)
		expect(isFinal("expired")).toBe(true)
		expect(isFinal("revised")).toBe(false)
		expect(isFinal(null)).toBe(false)
	})
})

describe("noticeKind", () => {
	it("shows waiting in amber, accepted in green and an end in the site's tint", () => {
		expect(noticeKind("revised")).toBe("warning")
		expect(noticeKind("revisionRequested")).toBe("warning")
		expect(noticeKind("accepted")).toBe("success")
		expect(noticeKind("rejected")).toBe("neutral")
		expect(noticeKind("expired")).toBe("neutral")
	})
})

describe("a contract's offer", () => {
	// The words OfferAnswer reads under its prefix, and the notice each status leads to (ContractOffer)
	const ANSWER = [
		"decide",
		"decideHint",
		"accept",
		"revise",
		"reject",
		"acceptConfirm",
		"questionMark",
		"reviseLabel",
		"reviseHint",
		"reviseSend",
		"rejectTitle",
		"rejectLabel",
		"rejectHint",
	]
	const NOTICES = [
		"revised",
		"answerBy",
		"revisionRequested",
		"accepted",
		"rejected",
		"expiredOn",
		"expiredAfter",
		"newRequest",
		"fullStop",
	]

	it("has every answer word and notice, in each language", () => {
		for (const messages of [en, ar]) {
			const offer = messages.dashboard.contracts.offer as unknown as Record<
				string,
				unknown
			>
			for (const key of ANSWER) expect(offer[key], key).toBeTruthy()
			const notices = offer.notices as Record<string, string>
			for (const key of NOTICES) expect(notices[key], key).toBeTruthy()
		}
	})

	it("says the same of a contract as of a quotation for every status", () => {
		for (const [status, notice] of [
			["Revision Requested", "revisionRequested"],
			["Accepted", "accepted"],
			["Rejected", "rejected"],
			["Expired", "expired"],
		] as const) {
			expect(quotationNotice(status, false)).toBe(notice)
		}
		expect(quotationNotice("Revised", true)).toBe("revised")
		expect(quotationNotice("Open", true)).toBeNull()
		// Past its Valid Till, an awaiting contract reads as expired
		expect(quotationNotice("Open", false)).toBe("expired")
		expect(quotationNotice("Revised", false)).toBe("expired")
	})
})
