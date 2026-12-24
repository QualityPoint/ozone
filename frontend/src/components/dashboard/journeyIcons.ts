/** Each journey page's icon, the same on the sidebar's steps and the overview's cards. */
import type { Component } from "vue"
import LucideBuilding2 from "~icons/lucide/building-2"
import LucideClipboardList from "~icons/lucide/clipboard-list"
import LucideFileText from "~icons/lucide/file-text"
import LucideHandshake from "~icons/lucide/handshake"

import type { JourneyPage } from "@/utils/journey"

export const journeyIcons: Record<JourneyPage, Component> = {
	facilities: LucideBuilding2,
	requests: LucideClipboardList,
	quotations: LucideFileText,
	contracts: LucideHandshake,
}
