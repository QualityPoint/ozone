import { computed, ref } from "vue"

import { type RecordPage, type RecordView, saveView } from "@/services/portal"
import { useDashboardStore } from "@/stores/dashboard"

/**
 * A record page's grid or list (CON-P021 rules 5-7): the user's choice from the overview, a grid until
 * one is made. Switching shows it at once and keeps it; a choice that can't be saved still holds for
 * this visit.
 */
export function useRecordView(page: RecordPage) {
	const dashboard = useDashboardStore()
	const chosen = ref<RecordView | null>(null)
	const view = computed<RecordView>(
		() => chosen.value ?? dashboard.overview?.views?.[page] ?? "grid",
	)

	async function choose(next: RecordView): Promise<void> {
		if (next === view.value) return
		chosen.value = next
		if (dashboard.overview?.views) dashboard.overview.views[page] = next
		try {
			await saveView(page, next)
		} catch {
			// The page keeps showing the choice; it just isn't remembered
		}
	}

	return { view, choose }
}
