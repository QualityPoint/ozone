<template>
	<!-- The filters match nothing (Mockup 14 Board 8, CON-Q139) -->
	<BaseCard class="p-8 text-center">
		<p class="font-extrabold text-site-heading">{{ t("dashboard.filters.none") }}</p>
		<button type="button" :class="[outlineButton, 'mt-3']" @click="emit('clear')">
			<LucideX class="size-3.5" aria-hidden="true" />
			{{ t("dashboard.filters.clear") }}
		</button>
	</BaseCard>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"
import LucideX from "~icons/lucide/x"

import BaseCard from "@/components/base/BaseCard.vue"
import { outlineButton } from "@/components/dashboard/rowButtons"

const emit = defineEmits<{ clear: [] }>()
const { t } = useI18n()
</script>
