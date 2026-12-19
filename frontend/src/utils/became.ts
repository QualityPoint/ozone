import type { RouteLocationRaw } from "vue-router"

import { dashboardPath, localePath } from "@/config/site"
import type { Became } from "@/services/portal"
import type { LocaleCode } from "@/types"

/**
 * Where a moved-on request (or a submitted quotation) opens what it became: its quotation on the Quotations page, or
 * its contract on the Contracts page, opened there (`?open=`). CON-P021 rule 2, task CON-S032.
 */
export function becameLink(became: Became, code: LocaleCode): RouteLocationRaw {
	const page =
		became.doctype === "Service Contract" ? "contracts" : "quotations"
	return {
		path: localePath(`${dashboardPath}/${page}`, code),
		query: { open: became.name },
	}
}

/** The button's words: "Open quotation" or "Open contract" (dashboard.requests.moved). */
export function becameLabel(became: Became): string {
	return became.doctype === "Service Contract"
		? "dashboard.requests.moved.openContract"
		: "dashboard.requests.moved.openQuotation"
}
