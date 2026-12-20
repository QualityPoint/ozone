<template>
	<!-- One record, as a card in a grid or a row in a list (RecordList; Mockup 14 Boards 2, 4, 5, 7).
	     In a grid every card of a page has one height, its actions at the bottom (CON-P021 rule 8): the
	     buttons are never cut, and text that doesn't fit scrolls above them. A card opened (`expanded`)
	     takes a row of its own and grows with what it shows. -->
	<li
		class="dash-rise min-w-0"
		:class="view === 'grid' && expanded ? 'md:col-span-2 xl:col-span-3' : ''"
	>
		<div
			class="min-w-0 transition"
			:class="[
				view === 'grid'
					? 'flex flex-col overflow-hidden rounded-3xl border border-site-line/70 p-5 shadow-card'
					: 'px-5 py-4',
				view === 'grid' && !expanded ? height : '',
				muted ? 'bg-site-hover/30' : view === 'grid' ? 'bg-site-bg' : '',
				highlight,
			]"
		>
			<div
				:class="
					view === 'grid'
						? 'flex min-h-0 flex-1 flex-col gap-3'
						: ['grid gap-3 lg:items-center lg:gap-4', LIST_COLUMNS]
				"
			>
				<!-- In a grid, the icon and the status share the card's top line -->
				<div v-if="view === 'grid'" class="flex items-start justify-between gap-3">
					<span class="grid size-11 shrink-0 place-items-center rounded-xl bg-site-hover text-brand-green dark:text-brand-leaf">
						<slot name="icon" />
					</span>
					<slot name="badge" />
				</div>
				<!-- The card's text: in a grid it scrolls if it can't fit; in a list its parts are columns -->
				<div :class="view === 'grid' ? 'flex min-h-0 flex-col gap-3 overflow-y-auto' : 'contents'">
					<div class="flex min-w-0 shrink-0 gap-3">
						<span
							v-if="view === 'list'"
							class="grid size-11 shrink-0 place-items-center rounded-xl bg-site-hover text-brand-green dark:text-brand-leaf"
						>
							<slot name="icon" />
						</span>
						<div class="min-w-0 break-words">
							<slot name="title" />
							<!-- A row with a status says the rest under its title (Mockup 14 Board 4) -->
							<slot v-if="view === 'list' && $slots.badge" name="third" />
						</div>
					</div>
					<div class="min-w-0 shrink-0"><slot name="extra" /></div>
					<div v-if="view === 'grid' && $slots.third" class="min-w-0 shrink-0"><slot name="third" /></div>
				</div>
				<div v-if="view === 'list'" class="min-w-0">
					<slot name="badge"><slot name="third" /></slot>
				</div>
				<div class="flex min-w-0 shrink-0 flex-wrap items-center gap-2" :class="view === 'grid' ? 'mt-auto' : ''">
					<slot name="actions" />
				</div>
			</div>
			<slot />
		</div>
	</li>
</template>

<script lang="ts" setup>
import type { RecordView } from "@/services/portal"
import { LIST_COLUMNS } from "./recordColumns"

defineProps<{
	view: RecordView
	/** The grid card's one height, the same for the whole page. */
	height: string
	expanded?: boolean
	/** A record that has moved on: tinted, read only (CON-P021 rule 2). */
	muted?: boolean
	/** The classes that draw attention to it (waiting for an answer, landed on). */
	highlight?: string
}>()
</script>
