/** What the dashboard's sidebar says about the steps of the producer's journey (Mockup 03, option A). */
import type { NextStep, Overview } from "@/services/portal"

export type JourneyPage = "facilities" | "requests" | "quotations" | "contracts"

export interface JourneyHint {
	/** The message shown under the step. */
	message: string
	tone: "accent" | "amber" | "quiet"
}

/**
 * Whether a next step asks something of the producer: it names a record, and it isn't a transfer
 * Ozone's team is checking.
 */
export function asksProducer(step: NextStep): boolean {
	return Boolean(step.name) && step.kind !== "transfer_review"
}

/** A step's line: what waits there (the most pressing first), else where a new account starts. */
export function journeyHint(
	overview: Overview,
	page: JourneyPage,
): JourneyHint | null {
	const steps = overview.next_steps.filter((step) => step.section === page)
	const waiting = steps.find(asksProducer)
	if (waiting) {
		return {
			message: `dashboard.overview.next.${waiting.kind}`,
			tone: "accent",
		}
	}
	if (steps.some((step) => step.kind === "transfer_review")) {
		return {
			message: "dashboard.overview.next.transfer_review",
			tone: "amber",
		}
	}
	// A first facility, or a first request: no record to name yet
	if (steps.length)
		return { message: "dashboard.nav.startHere", tone: "accent" }
	if (page === "requests" && !overview.counts.facilities) {
		return { message: "dashboard.nav.afterFacility", tone: "quiet" }
	}
	return null
}
