/**
 * What a quotation's panel and card show by its status (Mockup 07, task CON-S008). The server decides what the
 * producer may do (ozone/portal/quotations.py: can_decide); these only choose the words.
 */
import type { QuotationDecision, QuotationStatus } from "@/services/portal"

/** The answers that carry the producer's message, which naqel requires (service_quotation.py: NEEDS_MESSAGE). */
export function needsMessage(decision: QuotationDecision): boolean {
	return decision === "Revision Requested" || decision === "Rejected"
}

/** A status as a message key, without spaces: "Revision Requested" → "RevisionRequested". */
export function statusKey(status: string): string {
	return status.replace(/\s+/g, "")
}

export type QuotationNotice =
	| "revised"
	| "revisionRequested"
	| "accepted"
	| "rejected"
	| "expired"

/** The notice under the quotation, where it stands; none while an Open one waits for the answer. An Open or Revised
 *  one that can no longer be answered has passed its Valid Till: it is expired, though naqel's daily job may not have
 *  marked it yet (set_expired_status). */
export function quotationNotice(
	status: QuotationStatus,
	canDecide: boolean,
): QuotationNotice | null {
	switch (status) {
		case "Open":
			return canDecide ? null : "expired"
		case "Revised":
			return canDecide ? "revised" : "expired"
		case "Revision Requested":
			return "revisionRequested"
		case "Accepted":
			return "accepted"
		case "Rejected":
			return "rejected"
		case "Expired":
			return "expired"
		default:
			return null
	}
}

/** The notices that say the quotation is over (rejected or expired): they point to raising a new request. */
export function isFinal(notice: QuotationNotice | null): boolean {
	return notice === "rejected" || notice === "expired"
}

/** The notice's look (BaseNotice): waiting on someone in amber, accepted in green, over in the site's tint
 *  (Mockup 07 Board 3). */
export function noticeKind(
	notice: QuotationNotice,
): "warning" | "success" | "neutral" {
	if (notice === "accepted") return "success"
	return isFinal(notice) ? "neutral" : "warning"
}
