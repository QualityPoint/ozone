<template>
	<!-- The records of a page: cards in a grid (three a row on a wide screen, two on a tablet, one on a
	     phone), or one row each under the columns' titles in a list (Mockup 14 Boards 2, 4, 7). Its items
	     are RecordCards. -->
	<div :class="view === 'list' ? 'overflow-hidden rounded-3xl border border-site-line/70 bg-site-bg shadow-card' : ''">
		<div
			v-if="view === 'list'"
			class="hidden gap-4 border-b border-site-line/70 bg-site-hover/50 px-5 py-2 text-label font-bold text-site-muted lg:grid"
			:class="LIST_COLUMNS"
		>
			<span v-for="column in columns" :key="column">{{ column }}</span>
		</div>
		<ul
			:class="
				view === 'grid'
					? 'grid items-start gap-3 md:grid-cols-2 xl:grid-cols-3'
					: 'divide-y divide-site-line/70'
			"
		>
			<slot />
		</ul>
	</div>
</template>

<script lang="ts" setup>
import type { RecordView } from "@/services/portal"
import { LIST_COLUMNS } from "./recordColumns"

/** `columns`: the list view's four titles. */
defineProps<{ view: RecordView; columns: string[] }>()
</script>
