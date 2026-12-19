import { reactive } from "vue"
import { useI18n } from "vue-i18n"

import { useFormSubmit } from "@/composables/useFormSubmit"
import {
	type ContractEntry,
	type ContractPayment,
	reportTransfer,
} from "@/services/portal"

/**
 * The payment panel of a contract Awaiting Payment (CON-S019, Mockup 11 Boards 1 to 3): what it shows, and the
 * client's report of a bank transfer. naqel decides the rest when the report is sent
 * (naqel/utils/contract/transfer.py: report_transfer).
 */

export type TransferField = "number" | "date" | "amount" | "file_url"

export interface TransferForm {
	number: string
	date: string
	amount: string
	file_url: string | null
}

/** A transfer can be reported while none is under review, and only to the company's bank account. */
export function canReport(payment: ContractPayment): boolean {
	return Boolean(payment.bank) && !payment.under_review
}

/** A new report: the amount prefilled with what is still to pay (Board 2). */
export function newTransfer(payment: ContractPayment): TransferForm {
	return {
		number: "",
		date: "",
		amount: payment.to_pay > 0 ? String(payment.to_pay) : "",
		file_url: null,
	}
}

/** Every field is required, and the amount is above nothing. */
export function transferErrors(
	form: TransferForm,
	t: (key: string) => string,
): Partial<Record<TransferField, string>> {
	const errors: Partial<Record<TransferField, string>> = {}
	if (!form.number.trim())
		errors.number = t("dashboard.contracts.payment.errors.number")
	if (!form.date) errors.date = t("dashboard.contracts.payment.errors.date")
	if (!(Number(form.amount) > 0))
		errors.amount = t("dashboard.contracts.payment.errors.amount")
	if (!form.file_url)
		errors.file_url = t("dashboard.contracts.payment.errors.receipt")
	return errors
}

/** The report's form for one contract; `reported` gets the contracts as they now are. */
export function useTransferReport(
	name: string,
	payment: ContractPayment,
	reported: (contracts: ContractEntry[]) => void,
) {
	const { t } = useI18n()
	const form = reactive<TransferForm>(newTransfer(payment))
	const { errors, busy, notice, submit } = useFormSubmit<TransferField>({
		validate: () => transferErrors(form, t),
		send: async () => {
			reported(
				await reportTransfer(name, {
					number: form.number.trim(),
					date: form.date,
					amount: Number(form.amount),
					file_url: form.file_url ?? "",
				}),
			)
		},
	})
	return { form, errors, busy, notice, submit }
}
