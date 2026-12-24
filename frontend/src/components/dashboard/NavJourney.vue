<template>
  <!-- The journey in the sidebar (Mockup 03, option A): its pages as steps in order, each with how many records it
       lists, how many wait for the producer, and what to do there (utils/journey). Collapsed (Mockup 04), its
       title is left to screen readers. -->
  <div>
    <p id="journey-title" :class="collapsed ? 'sr-only' : 'mb-1.5 px-3 text-label font-extrabold text-site-muted short:mb-0'">{{ t("dashboard.nav.journey") }}</p>
    <ol aria-labelledby="journey-title" :class="collapsed && 'flex flex-col items-center'">
      <li v-for="(step, index) in steps" :key="step.id" class="relative">
        <!-- The line to the next step -->
        <span
          v-if="index < steps.length - 1"
          :class="['absolute -bottom-1.5 top-[2.375rem] w-0.5 bg-site-line short:-bottom-1 short:top-9', collapsed ? 'start-[1.3125rem] short:start-[1.1875rem]' : 'start-[1.6875rem]']"
          aria-hidden="true"
        />
        <NavEntry
          :to="step.to"
          :icon="journeyIcons[step.id]"
          :label="t(`dashboard.nav.${step.id}`)"
          :collapsed="collapsed"
          step
          :total="step.total"
          :waiting="step.waiting"
          :hint="step.hint && { text: t(step.hint.message), tone: step.hint.tone }"
        />
      </li>
    </ol>
  </div>
</template>

<script lang="ts" setup>
import { storeToRefs } from "pinia"
import { computed } from "vue"
import { useI18n } from "vue-i18n"

import NavEntry from "@/components/dashboard/NavEntry.vue"
import { journeyIcons } from "@/components/dashboard/journeyIcons"
import { useLocale } from "@/composables/useLocale"
import { dashboardPages, dashboardPath, localePath } from "@/config/site"
import { useDashboardStore } from "@/stores/dashboard"
import { type JourneyPage, asksProducer, journeyHint } from "@/utils/journey"

defineProps<{ collapsed?: boolean }>()

const { t } = useI18n()
const { current } = useLocale()
const { overview } = storeToRefs(useDashboardStore())

/** Each step's count in the overview. */
const COUNTS = {
	facilities: "facilities",
	requests: "service_requests",
	quotations: "quotations",
	contracts: "contracts",
} as const

const steps = computed(() =>
	dashboardPages
		.filter((page) => "group" in page && page.group === "operations")
		.map((page) => {
			const id = page.id as JourneyPage
			const data = overview.value
			const total = data?.counts[COUNTS[id]] ?? 0
			const waiting =
				data?.next_steps.filter(
					(step) => step.section === id && asksProducer(step),
				).length ?? 0
			return {
				id,
				to: localePath(`${dashboardPath}${page.path}`, current.value),
				total,
				waiting,
				hint: (data && journeyHint(data, id)) || undefined,
			}
		}),
)
</script>
