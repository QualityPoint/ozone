import { describe, expect, it } from "vitest"

import { formatIban, formatMonth, formatNumber } from "../format"

describe("formatNumber", () => {
	it("groups thousands with Latin digits", () => {
		expect(formatNumber(50000)).toBe("50,000")
		expect(formatNumber(200)).toBe("200")
		expect(formatNumber(1234567.8)).toBe("1,234,568")
	})

	it("keeps at most the decimals asked for", () => {
		expect(formatNumber(15.29108, 2)).toBe("15.29")
		expect(formatNumber(16, 2)).toBe("16")
		expect(formatNumber(0.24, 2)).toBe("0.24")
	})
})

describe("formatMonth", () => {
	it("names Gregorian months in both languages", () => {
		expect(formatMonth(0, "en")).toBe("Jan")
		expect(formatMonth(0, "ar")).toBe("يناير")
		expect(formatMonth(11, "ar")).toBe("ديسمبر")
	})
})

// CON-Q125 (task CON-S031): what Frappe's frappe.utils.get_formatted_iban shows on ERPNext's Bank Account
describe("formatIban", () => {
	it("groups an IBAN in fours", () => {
		expect(formatIban("SA0380000000608010167519")).toBe(
			"SA03 8000 0000 6080 1016 7519",
		)
	})

	it("groups one stored with spaces the same way", () => {
		expect(formatIban("SA03 80000000 6080 10167519")).toBe(
			"SA03 8000 0000 6080 1016 7519",
		)
	})

	it("shows Burundi's, El Salvador's, Egypt's and Libya's as stored", () => {
		expect(formatIban("EG380019000500000000263180002")).toBe(
			"EG380019000500000000263180002",
		)
		expect(formatIban("LY83002048000020100120361")).toBe(
			"LY83002048000020100120361",
		)
	})

	it("leaves an empty IBAN empty", () => {
		expect(formatIban("")).toBe("")
	})
})
