import { describe, expect, it } from "vitest"

import { becameLabel, becameLink } from "../became"

// CON-P021 rules 2-3 (task CON-S032): a moved-on request, or a submitted quotation, opens what it became
describe("becameLink", () => {
	it("opens a quotation on the Quotations page, in the visitor's language", () => {
		const quotation = {
			doctype: "Service Quotation",
			name: "SRV-QTN-1",
			date: null,
		} as const
		expect(becameLink(quotation, "ar")).toEqual({
			path: "/dashboard/quotations",
			query: { open: "SRV-QTN-1" },
		})
		expect(becameLink(quotation, "en")).toEqual({
			path: "/en/dashboard/quotations",
			query: { open: "SRV-QTN-1" },
		})
	})

	it("opens a contract on the Contracts page", () => {
		const contract = {
			doctype: "Service Contract",
			name: "SRV-CONT-1",
			date: "2026-12-19",
		} as const
		expect(becameLink(contract, "en")).toEqual({
			path: "/en/dashboard/contracts",
			query: { open: "SRV-CONT-1" },
		})
		expect(becameLabel(contract)).toBe("dashboard.requests.moved.openContract")
	})
})
