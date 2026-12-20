import { computed, reactive, ref, watch } from "vue"

/** What a record is filtered on: its own key, its facility and its status. */
export interface Filtered {
	key: string
	facility: string
	status: string
}

/**
 * A record page's records by facility and status (CON-P021 rule 4, task CON-S039), filtered here as the
 * page holds them all. A record the producer acts on stays listed, though its new status no longer
 * matches (`keep`), until the filters change.
 */
export function useRecordFilters<T>(
	records: () => T[],
	of: (record: T) => Filtered,
) {
	const filters = reactive({ facility: "", status: "" })
	const kept = ref(new Set<string>())
	const shown = computed(() =>
		records().filter((record) => {
			const { key, facility, status } = of(record)
			if (kept.value.has(key)) return true
			return (
				(!filters.facility || facility === filters.facility) &&
				(!filters.status || status === filters.status)
			)
		}),
	)

	watch(filters, () => kept.value.clear(), { flush: "sync" })

	function keep(key: string): void {
		kept.value.add(key)
	}

	function clear(): void {
		filters.facility = ""
		filters.status = ""
	}

	return { filters, shown, keep, clear }
}
