import { describe, expect, it } from "vitest"

import { useRecordFilters } from "@/composables/useRecordFilters"

const RECORDS = [
	{ key: "QTN-1", facility: "Kitchen", status: "Open" },
	{ key: "QTN-2", facility: "Kitchen", status: "Accepted" },
	{ key: "REQ-3", facility: "Bakery", status: "Quotation" },
	{ key: "CON-4", facility: "", status: "preparing" },
]

function filtering() {
	return useRecordFilters(
		() => RECORDS.map((record) => ({ ...record })),
		(record) => record,
	)
}

const keys = (records: { key: string }[]) => records.map((record) => record.key)

describe("useRecordFilters", () => {
	it("lists every record at first", () => {
		expect(keys(filtering().shown.value)).toHaveLength(4)
	})

	it("lists one facility's records, or one status's", () => {
		const { filters, shown } = filtering()
		filters.facility = "Kitchen"
		expect(keys(shown.value)).toEqual(["QTN-1", "QTN-2"])
		filters.status = "Accepted"
		expect(keys(shown.value)).toEqual(["QTN-2"])
	})

	it("filters what is still being prepared", () => {
		const { filters, shown } = filtering()
		filters.status = "Quotation"
		expect(keys(shown.value)).toEqual(["REQ-3"])
		filters.status = "preparing"
		expect(keys(shown.value)).toEqual(["CON-4"])
	})

	it("keeps a record acted on until the filters change", () => {
		const { filters, shown, keep } = filtering()
		filters.status = "Open"
		keep("QTN-2")
		expect(keys(shown.value)).toEqual(["QTN-1", "QTN-2"])
		filters.facility = "Kitchen"
		expect(keys(shown.value)).toEqual(["QTN-1"])
	})

	it("shows every record again once cleared", () => {
		const { filters, shown, clear } = filtering()
		filters.facility = "Bakery"
		filters.status = "Open"
		expect(shown.value).toEqual([])
		clear()
		expect(keys(shown.value)).toHaveLength(4)
	})
})
