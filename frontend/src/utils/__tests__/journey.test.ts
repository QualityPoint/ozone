import { describe, expect, it } from "vitest"

import type { NextStep, Overview } from "@/services/portal"
import { asksProducer, journeyHint } from "@/utils/journey"

const pay: NextStep = { kind: "pay", section: "contracts", name: "CT-1" }
const review: NextStep = {
	kind: "transfer_review",
	section: "contracts",
	name: "CT-2",
}

function overview(next_steps: NextStep[], facilities = 1): Overview {
	return { next_steps, counts: { facilities } } as unknown as Overview
}

describe("asksProducer", () => {
	it("counts neither a transfer under review nor a first record to add", () => {
		expect(asksProducer(pay)).toBe(true)
		expect(asksProducer(review)).toBe(false)
		expect(asksProducer({ kind: "facility", section: "facilities" })).toBe(
			false,
		)
	})
})

describe("journeyHint", () => {
	it("says what waits on a page, the most pressing first", () => {
		const sign: NextStep = { kind: "sign", section: "contracts", name: "CT-3" }
		expect(journeyHint(overview([review, pay, sign]), "contracts")).toEqual({
			message: "dashboard.overview.next.pay",
			tone: "accent",
		})
		expect(journeyHint(overview([pay]), "quotations")).toBeNull()
	})

	it("shows a transfer under review as waiting on Ozone", () => {
		expect(journeyHint(overview([review]), "contracts")).toEqual({
			message: "dashboard.overview.next.transfer_review",
			tone: "amber",
		})
	})

	it("points a new account to its first facility, then its first request", () => {
		const first = overview([{ kind: "facility", section: "facilities" }], 0)
		expect(journeyHint(first, "facilities")?.message).toBe(
			"dashboard.nav.startHere",
		)
		expect(journeyHint(first, "requests")).toEqual({
			message: "dashboard.nav.afterFacility",
			tone: "quiet",
		})
		const then = overview([{ kind: "request", section: "requests" }])
		expect(journeyHint(then, "requests")?.message).toBe(
			"dashboard.nav.startHere",
		)
	})
})
