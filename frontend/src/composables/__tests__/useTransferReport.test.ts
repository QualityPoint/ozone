import { describe, expect, it } from "vitest"

import type { ContractPayment } from "@/services/portal"

import { canReport, newTransfer, transferErrors } from "../useTransferReport"

const BANK = {
	bank: "Saudi National Bank",
	account_name: "Ozone Environmental Services Co.",
	iban: "SA0380000000608010167519",
	reference: "SRV-CON-2026-00041",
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
		can_pay_online: false,
		...fields,
	}
}

const t = (key: string) => key

describe("useTransferReport", () => {
	it("offers a report only to the company's bank, and not while one is under review", () => {
		expect(canReport(payment())).toBe(true)
		expect(canReport(payment({ bank: null }))).toBe(false)
		const transfer = {
			number: "778123",
			date: "2026-12-14",
			amount: 3680,
			currency: "SAR",
		}
		expect(canReport(payment({ under_review: transfer }))).toBe(false)
		// Refused: the client may report again
		expect(
			canReport(payment({ refused: { ...transfer, reason: "Not received." } })),
		).toBe(true)
	})

	it("prefills the amount with what is still to pay", () => {
		expect(newTransfer(payment({ to_pay: 1200.5 }))).toEqual({
			number: "",
			date: "",
			amount: "1200.5",
			file_url: null,
		})
		expect(newTransfer(payment({ to_pay: 0 })).amount).toBe("")
	})

	it("requires the number, date, a positive amount and the receipt", () => {
		expect(
			Object.keys(transferErrors(newTransfer(payment()), t)).sort(),
		).toEqual(["date", "file_url", "number"])
		expect(
			transferErrors(
				{
					number: " ",
					date: "2026-12-14",
					amount: "0",
					file_url: "/private/files/r.pdf",
				},
				t,
			),
		).toEqual({
			number: "dashboard.contracts.payment.errors.number",
			amount: "dashboard.contracts.payment.errors.amount",
		})
		expect(
			transferErrors(
				{
					number: "778123",
					date: "2026-12-14",
					amount: "3680",
					file_url: "/private/files/r.pdf",
				},
				t,
			),
		).toEqual({})
	})
})
