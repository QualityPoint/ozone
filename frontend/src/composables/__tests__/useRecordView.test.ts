import { createPinia, setActivePinia } from "pinia"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { useRecordView } from "@/composables/useRecordView"
import { type Overview, saveView } from "@/services/portal"
import { useDashboardStore } from "@/stores/dashboard"

vi.mock("@/services/portal", () => ({
	getOverview: vi.fn(),
	saveView: vi.fn(() => Promise.resolve()),
}))

beforeEach(() => {
	setActivePinia(createPinia())
	vi.mocked(saveView).mockClear()
})

describe("useRecordView", () => {
	it("shows a grid until the user chooses", () => {
		expect(useRecordView("requests").view.value).toBe("grid")
	})

	it("shows the saved choice of its own page", () => {
		useDashboardStore().overview = {
			views: { contracts: "list" },
		} as unknown as Overview
		expect(useRecordView("contracts").view.value).toBe("list")
		expect(useRecordView("requests").view.value).toBe("grid")
	})

	it("switches at once and saves", async () => {
		const { view, choose } = useRecordView("facilities")
		await choose("list")
		expect(view.value).toBe("list")
		expect(saveView).toHaveBeenCalledWith("facilities", "list")
	})

	it("saves nothing when the view is already shown", async () => {
		await useRecordView("facilities").choose("grid")
		expect(saveView).not.toHaveBeenCalled()
	})

	it("keeps the choice for the visit when it can't be saved", async () => {
		vi.mocked(saveView).mockRejectedValueOnce(new Error("offline"))
		const { view, choose } = useRecordView("quotations")
		await choose("list")
		expect(view.value).toBe("list")
	})
})
