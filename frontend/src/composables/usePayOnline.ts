import { ref } from "vue"

import { canReport } from "@/composables/useTransferReport"
import { type ContractPayment, payOnline } from "@/services/portal"

/**
 * Pay Online of a contract Awaiting Payment (CON-S027, Mockup 11 Board 1): the Moyasar checkout of a Payment
 * Request against it, opened in the same tab. The server says when it is offered (ozone/portal/contracts.py:
 * _can_pay_online): a checkout can be given and no transfer is under review (CON-Q113, CON-Q114). Once paid,
 * Moyasar brings the client back to the Contracts page (return_page, CON-Q115).
 */

/** Pay Online is offered for this payment. */
export function canPayOnline(
	payment: ContractPayment | null | undefined,
): boolean {
	return Boolean(payment?.can_pay_online)
}

/**
 * Where the overview's "pay" step lands (`?pay=<contract>`, CON-Q117): the payment panel, both ways to pay showing,
 * when Pay Online is offered; else the transfer form, when a transfer can be reported; else nowhere.
 */
export function payLanding(
	payment: ContractPayment | null | undefined,
): "panel" | "form" | null {
	if (!payment) return null
	if (canPayOnline(payment)) return "panel"
	return canReport(payment) ? "form" : null
}

/** Opens the checkout of a contract; `paying` holds its name until the page leaves, `failed` when it couldn't. */
export function usePayOnline(
	open: (url: string) => void = (url) => window.location.assign(url),
) {
	const paying = ref<string | null>(null)
	const failed = ref<string | null>(null)

	async function pay(name: string) {
		paying.value = name
		failed.value = null
		try {
			const { url } = await payOnline(name)
			if (!url) throw new Error("No checkout")
			open(url)
		} catch {
			failed.value = name
			paying.value = null
		}
	}

	return { paying, failed, pay }
}
