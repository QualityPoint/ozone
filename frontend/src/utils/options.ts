import type { Option } from "@/services/portal"

/** A filter's options, "All" first: its empty value filters nothing. */
export function withAll(options: Option[], all: string): Option[] {
	return [{ value: "", label: all }, ...options]
}
