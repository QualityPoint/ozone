import { beforeEach, describe, expect, it, vi } from "vitest"

import { type ContractPayment, payOnline } from "@/services/portal"

import { canPayOnline, payLanding, usePayOnline } from "../usePayOnline"

vi.mock("@/services/portal", () => ({ payOnline: vi.fn() }))

const BANK = {
	bank: "Saudi National Bank",
	account_name: "Ozone Environmental Services Co.",
	iban: "SA0380000000608010167519",
	reference: "SRV-CON-2026-00041",
}
const TRANSFER = {
	number: "778123",
	date: "2026-12-14",
	amount: 3680,
	currency: "SAR",
}

function payment(fields: Partial<ContractPayment> = {}): ContractPayment {
	return {
		required: 3680,
		received: 0,
		to_pay: 3680,
		currency: "SAR",
		bank: BANK,
		under_review: null,
		refused: null,
		can_pay_online: true,
		...fields,
	}
}

describe("usePayOnline", () => {
	// In braces: a function returned from beforeEach would run as its teardown
	beforeEach(() => {
		vi.mocked(payOnline).mockReset()
	})

	it("offers Pay Online only when the server does", () => {
		expect(canPayOnline(payment())).toBe(true)
		// Under review, or no checkout to give: the server says so (CON-Q113, CON-Q114)
		expect(canPayOnline(payment({ can_pay_online: false }))).toBe(false)
		expect(canPayOnline(null)).toBe(false)
	})

	it("lands the overview's pay step on the panel, else on the transfer form", () => {
		expect(payLanding(payment())).toBe("panel")
		expect(payLanding(payment({ can_pay_online: false }))).toBe("form")
		expect(
			payLanding(payment({ can_pay_online: false, under_review: TRANSFER })),
		).toBeNull()
		expect(
			payLanding(payment({ can_pay_online: false, bank: null })),
		).toBeNull()
		expect(payLanding(null)).toBeNull()
	})

	it("opens the checkout the server gives", async () => {
		vi.mocked(payOnline).mockResolvedValue({
			url: "http://site/moyasar_checkout?token=x",
		})
		const open = vi.fn()
		const { paying, failed, pay } = usePayOnline(open)
		await pay("SRV-CON-2026-00041")
		expect(payOnline).toHaveBeenCalledWith("SRV-CON-2026-00041")
		expect(open).toHaveBeenCalledWith("http://site/moyasar_checkout?token=x")
		expect(paying.value).toBe("SRV-CON-2026-00041")
		expect(failed.value).toBeNull()
	})

	it("says so when the checkout can't be opened", async () => {
		vi.mocked(payOnline).mockImplementation(async () => {
			throw new Error("Not Available")
		})
		const open = vi.fn()
		const { paying, failed, pay } = usePayOnline(open)
		await pay("SRV-CON-2026-00041")
		expect(open).not.toHaveBeenCalled()
		expect(paying.value).toBeNull()
		expect(failed.value).toBe("SRV-CON-2026-00041")
	})

	it("never opens an empty address", async () => {
		vi.mocked(payOnline).mockImplementation(async () => ({ url: "" }))
		const open = vi.fn()
		const { failed, pay } = usePayOnline(open)
		await pay("SRV-CON-2026-00041")
		expect(open).not.toHaveBeenCalled()
		expect(failed.value).toBe("SRV-CON-2026-00041")
	})
})
