<template>
  <!-- One page in the sidebar (Mockup 03, option A; collapsed, Mockup 04): its icon, filled in red on the open
       page, its name, how many records it lists, how many wait and what to do. Collapsed, only the icon and what
       waits show; the name and the line are its tooltip, and stay in the link for screen readers. -->
  <Tooltip :disabled="!collapsed" :placement="rtl ? 'left' : 'right'" :hover-delay="0.1">
    <RouterLink
      :to="to"
      :class="[
        'group relative flex rounded-xl text-caption font-bold text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red',
        'aria-[current=page]:bg-brand-red/10 aria-[current=page]:before:absolute aria-[current=page]:before:inset-y-2 aria-[current=page]:before:start-0 aria-[current=page]:before:w-[3px] aria-[current=page]:before:rounded-full aria-[current=page]:before:bg-brand-red aria-[current=page]:before:content-[\'\']',
        collapsed ? 'size-11 items-center justify-center short:size-10' : 'items-start gap-3 px-3 py-1.5 short:py-1',
      ]"
    >
      <span
        :class="[
          'relative grid size-8 shrink-0 place-items-center rounded-full border-2 group-aria-[current=page]:border-brand-red group-aria-[current=page]:bg-brand-red group-aria-[current=page]:text-white',
          step ? 'border-site-line bg-site-bg' : 'border-transparent',
        ]"
        aria-hidden="true"
      >
        <component :is="icon" class="size-4" />
      </span>
      <span :class="collapsed ? 'sr-only' : 'min-w-0 flex-1'">
        <span class="flex min-h-8 items-center gap-2">
          {{ label }}
          <span v-if="waiting" class="grid h-[1.375rem] min-w-[1.375rem] place-items-center rounded-full bg-brand-red px-1.5 text-label font-extrabold text-white">
            {{ formatNumber(waiting) }}
          </span>
          <span v-if="total && !collapsed" class="ms-auto text-label font-bold text-site-muted">{{ formatNumber(total) }}</span>
        </span>
        <span v-if="hint" :class="['block text-label font-medium', TONES[hint.tone]]">{{ hint.text }}</span>
      </span>
      <template v-if="collapsed">
        <span
          v-if="waiting"
          class="absolute -top-0.5 end-0 grid h-[1.125rem] min-w-[1.125rem] place-items-center rounded-full border-2 border-site-bg bg-brand-red px-1 text-[0.6875rem] font-extrabold leading-none text-white"
          aria-hidden="true"
        >
          {{ formatNumber(waiting) }}
        </span>
        <span v-else-if="hint?.tone === 'amber'" class="absolute end-1.5 top-1.5 size-2.5 rounded-full bg-amber-600" aria-hidden="true" />
      </template>
    </RouterLink>
    <template #body>
      <NavTip :label="label" :hint="hint" />
    </template>
  </Tooltip>
</template>

<script lang="ts" setup>
import { Tooltip } from "frappe-ui"
import type { Component } from "vue"
import type { RouteLocationRaw } from "vue-router"

import NavTip from "@/components/dashboard/NavTip.vue"
import { useLocale } from "@/composables/useLocale"
import { formatNumber } from "@/utils/format"
import type { JourneyHint } from "@/utils/journey"

defineProps<{
	to: RouteLocationRaw
	icon: Component
	label: string
	collapsed?: boolean
	/** A journey step: its icon is ringed, for the line that joins the steps. */
	step?: boolean
	total?: number
	waiting?: number
	/** The line under its name, translated. */
	hint?: { text: string; tone: JourneyHint["tone"] }
}>()

const { rtl } = useLocale()

const TONES = {
	accent: "text-site-accent",
	amber: "text-amber-700 dark:text-amber-300",
	quiet: "text-site-muted",
}
</script>
