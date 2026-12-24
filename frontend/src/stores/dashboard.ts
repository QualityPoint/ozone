import { defineStore } from "pinia"
import { computed, ref } from "vue"

import { type Overview, getOverview } from "@/services/portal"
import { asksProducer } from "@/utils/journey"

/**
 * The producer's overview (ozone.api.portal.get_overview), for the overview page and the menu's
 * counts. The layout reloads it on every dashboard page, so both follow what the producer just did.
 */
export const useDashboardStore = defineStore("dashboard", () => {
	const overview = ref<Overview | null>(null)
	const failed = ref(false)

	async function load(): Promise<void> {
		try {
			overview.value = await getOverview()
			failed.value = false
		} catch {
			failed.value = true
		}
	}

	/** Whether any record waits for the producer (a signature, a payment, an answer). */
	const anythingWaits = computed(() =>
		(overview.value?.next_steps ?? []).some(asksProducer),
	)

	return { overview, failed, anythingWaits, load }
})
