<template>
  <!-- The dashboard's sidebar (Mockup 03, option A): who the account belongs to, the one action, the overview, the
       journey's steps, the account's pages and Ozone's contacts. At the side on desktop, where it collapses to its
       icons (Mockup 04), and in a drawer on phones (DashboardDrawer). -->
  <nav :aria-label="t('dashboard.nav.label')" :class="['flex flex-col gap-3 p-4 short:p-3', collapsed ? 'items-center short:gap-1' : 'short:gap-2']">
    <Tooltip v-if="producer" :disabled="!collapsed" :placement="side" :hover-delay="0.1">
      <RouterLink
        :to="link('establishment')"
        aria-current-value="false"
        :class="[
          'flex shrink-0 items-center gap-3 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red',
          collapsed ? 'rounded-xl' : 'rounded-2xl border border-site-line bg-site-card p-3 hover:bg-site-hover short:p-2',
        ]"
      >
        <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-red to-brand-deep text-title font-extrabold text-white short:size-10" aria-hidden="true">
          {{ initial }}
        </span>
        <span :class="collapsed ? 'sr-only' : 'min-w-0 flex-1'">
          <span class="line-clamp-2 text-caption font-extrabold text-site-heading short:line-clamp-1">{{ producer.title }}</span>
          <span class="mt-1 inline-block short:mt-0 rounded-ee-xl rounded-ss-xl bg-brand-red px-2.5 text-label font-bold text-white">{{ t(`dashboard.stage.${producer.doctype}`) }}</span>
        </span>
        <LucideChevronRight v-if="!collapsed" class="size-4 shrink-0 text-site-muted rtl:-scale-x-100" aria-hidden="true" />
      </RouterLink>
      <template #body>
        <NavTip :label="producer.title" />
      </template>
    </Tooltip>

    <!-- A request needs a facility: an account without one is asked for it first -->
    <Tooltip :disabled="!collapsed" :placement="side" :hover-delay="0.1">
      <BaseButton
        :to="link(needsFacility ? 'facilities' : 'requests')"
        aria-current-value="false"
        :class="collapsed ? 'size-11 shrink-0 !p-0 short:size-10' : 'w-full !py-2.5 short:!py-2'"
      >
        <LucidePlus class="size-4" aria-hidden="true" />
        <span :class="collapsed && 'sr-only'">{{ action }}</span>
      </BaseButton>
      <template #body>
        <NavTip :label="action" />
      </template>
    </Tooltip>

    <NavEntry :to="link('overview')" :icon="LucideLayoutDashboard" :label="t('dashboard.nav.overview')" :collapsed="collapsed" class="aria-[current=page]:text-site-accent" />

    <span v-if="collapsed" class="h-px w-9 shrink-0 bg-site-line" aria-hidden="true" />
    <NavJourney :collapsed="collapsed" />
    <span v-if="collapsed" class="h-px w-9 shrink-0 bg-site-line" aria-hidden="true" />

    <div>
      <p :class="collapsed ? 'sr-only' : 'mb-1 px-3 text-label font-extrabold text-site-muted short:mb-0'">{{ t("dashboard.nav.groups.account") }}</p>
      <ul class="space-y-1 short:space-y-0">
        <li v-for="page in ACCOUNT" :key="page.id">
          <NavEntry :to="link(page.id)" :icon="page.icon" :label="t(`dashboard.nav.${page.id}`)" :collapsed="collapsed" class="aria-[current=page]:text-site-accent" />
        </li>
      </ul>
    </div>

    <!-- The foot: the contacts and the collapse button, on one row on a short window -->
    <div :class="['mt-auto flex flex-col gap-2', collapsed ? 'items-center short:gap-1' : 'short:flex-row short:items-center short:justify-between']">
      <NavHelp :collapsed="collapsed" />
      <template v-if="collapsible">
        <span v-if="collapsed" class="h-px w-9 shrink-0 bg-site-line" aria-hidden="true" />
        <button
          type="button"
          :class="[
            'flex shrink-0 items-center gap-3 text-caption font-bold text-site-muted transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red',
            collapsed
              ? 'size-11 justify-center rounded-xl short:size-10'
              : 'border-t border-site-line px-3 pt-3 short:ms-auto short:size-10 short:justify-center short:rounded-xl short:border-0 short:p-0',
          ]"
          :aria-expanded="!collapsed"
          :title="t(collapsed ? 'dashboard.nav.expand' : 'dashboard.nav.collapse')"
          @click="emit('toggle')"
        >
          <LucidePanelLeftOpen v-if="collapsed" class="size-5 shrink-0 rtl:-scale-x-100" aria-hidden="true" />
          <LucidePanelLeftClose v-else class="size-5 shrink-0 rtl:-scale-x-100" aria-hidden="true" />
          <span :class="collapsed ? 'sr-only' : 'short:sr-only'">{{ t(collapsed ? "dashboard.nav.expand" : "dashboard.nav.collapse") }}</span>
        </button>
      </template>
    </div>
  </nav>
</template>

<script lang="ts" setup>
import { Tooltip } from "frappe-ui"
import { storeToRefs } from "pinia"
import { computed } from "vue"
import { useI18n } from "vue-i18n"
import LucideChevronRight from "~icons/lucide/chevron-right"
import LucideLandmark from "~icons/lucide/landmark"
import LucideLayoutDashboard from "~icons/lucide/layout-dashboard"
import LucidePanelLeftClose from "~icons/lucide/panel-left-close"
import LucidePanelLeftOpen from "~icons/lucide/panel-left-open"
import LucidePlus from "~icons/lucide/plus"
import LucideUserRound from "~icons/lucide/user-round"

import BaseButton from "@/components/base/BaseButton.vue"
import NavEntry from "@/components/dashboard/NavEntry.vue"
import NavHelp from "@/components/dashboard/NavHelp.vue"
import NavJourney from "@/components/dashboard/NavJourney.vue"
import NavTip from "@/components/dashboard/NavTip.vue"
import { useLocale } from "@/composables/useLocale"
import {
	type DashboardPageId,
	dashboardPages,
	dashboardPath,
	localePath,
} from "@/config/site"
import { useDashboardStore } from "@/stores/dashboard"
import { useUserStore } from "@/stores/user"

defineProps<{
	/** Only its icons. */
	collapsed?: boolean
	/** It has the button that collapses and expands it (at the side on desktop). */
	collapsible?: boolean
}>()
const emit = defineEmits<{ toggle: [] }>()

const { t } = useI18n()
const { current, rtl } = useLocale()
const { overview } = storeToRefs(useDashboardStore())
const { producer } = storeToRefs(useUserStore())

// Tooltips open away from the sidebar
const side = computed(() => (rtl.value ? "left" : "right"))

const ACCOUNT = [
	{ id: "profile", icon: LucideUserRound },
	{ id: "establishment", icon: LucideLandmark },
] as const

const initial = computed(() =>
	Array.from(producer.value?.title.trim() ?? "")[0]?.toUpperCase(),
)

// Not before the overview loads: the button would change under the visitor
const needsFacility = computed(
	() => overview.value !== null && !overview.value.counts.facilities,
)
const action = computed(() =>
	t(
		needsFacility.value
			? "dashboard.overview.empty.facilities"
			: "dashboard.overview.newRequest",
	),
)

function link(id: DashboardPageId): string {
	const page = dashboardPages.find((entry) => entry.id === id)
	return localePath(`${dashboardPath}${page?.path ?? ""}`, current.value)
}
</script>
