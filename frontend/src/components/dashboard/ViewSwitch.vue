<template>
	<!-- Grid or list, on a record page (Mockup 14 Boards 1, 7; CON-P021 rule 5) -->
	<div
		class="inline-flex shrink-0 rounded-full border-2 border-site-line bg-site-bg p-0.5"
		role="group"
		:aria-label="t('dashboard.view.label')"
	>
		<button
			v-for="option in OPTIONS"
			:key="option.view"
			type="button"
			:class="[
				'inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-label font-bold transition',
				'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-leaf',
				view === option.view
					? 'bg-brand-green text-white'
					: 'text-site-muted hover:text-site-heading',
			]"
			:aria-pressed="view === option.view"
			@click="emit('choose', option.view)"
		>
			<component :is="option.icon" class="size-3.5" aria-hidden="true" />
			{{ t(`dashboard.view.${option.view}`) }}
		</button>
	</div>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"
import LucideLayoutGrid from "~icons/lucide/layout-grid"
import LucideList from "~icons/lucide/list"

import type { RecordView } from "@/services/portal"

defineProps<{ view: RecordView }>()
const emit = defineEmits<{ choose: [view: RecordView] }>()
const { t } = useI18n()

const OPTIONS = [
	{ view: "grid", icon: LucideLayoutGrid },
	{ view: "list", icon: LucideList },
] as const
</script>
