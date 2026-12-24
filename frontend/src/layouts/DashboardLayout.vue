<template>
  <!-- The producer's dashboard (docs/producer_dashboard/frontend.md): a top bar with the logo and the
       controls; the sidebar at the side on desktop and in a drawer below that width; the page on the
       site's tint. The overview (stores/dashboard) is loaded again on each page and after each change
       (services/http: CHANGED), for the sidebar's counts. -->
  <div class="flex min-h-screen flex-col bg-site-tint">
    <a
      href="#main"
      class="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-site-bg focus:px-4 focus:py-2 focus:font-bold focus:text-site-heading focus:shadow-card"
    >
      {{ t("a11y.skipToContent") }}
    </a>
    <header class="sticky top-0 z-40 border-b border-site-line bg-site-bg/90 backdrop-blur-xl">
      <BrandStripe />
      <div class="flex h-16 items-center justify-between gap-2 px-4 sm:px-6">
        <div class="flex min-w-0 items-center gap-1 sm:gap-3">
          <button
            v-if="producer"
            type="button"
            class="relative grid size-10 shrink-0 place-items-center rounded-xl text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red lg:hidden"
            :aria-expanded="menuOpen"
            aria-controls="dashboard-drawer"
            :aria-label="t('a11y.openMenu')"
            @click="menuOpen = true"
          >
            <LucideMenu class="size-6" aria-hidden="true" />
            <span v-if="anythingWaits" class="absolute end-1.5 top-1.5 size-2 rounded-full bg-brand-red" aria-hidden="true" />
          </button>
          <RouterLink :to="home" :aria-label="t('a11y.home')" class="shrink-0">
            <BrandLogo :height="48" class="max-sm:!w-[96px] max-sm:!h-auto" />
          </RouterLink>
        </div>
        <div class="flex items-center gap-1">
          <NotificationBell v-if="producer" />
          <ThemeToggle />
          <LanguageSwitcher />
          <!-- Below the desktop's width it's in the drawer: the bar has no room for it at 320 px -->
          <button
            type="button"
            :class="[
              'grid size-10 place-items-center rounded-xl text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red',
              producer && 'max-lg:hidden',
            ]"
            :aria-label="t('dashboard.logout')"
            :title="t('dashboard.logout')"
            @click="logOut"
          >
            <LucideLogOut class="size-5 rtl:-scale-x-100" aria-hidden="true" />
          </button>
        </div>
      </div>
    </header>

    <DashboardDrawer v-if="producer" v-model:open="menuOpen">
      <DashboardNav class="flex-1" />
      <button
        type="button"
        class="mx-4 mb-4 flex items-center gap-3 rounded-xl px-3 py-2.5 text-caption font-bold text-site-muted transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red"
        @click="logOut"
      >
        <LucideLogOut class="size-5 rtl:-scale-x-100" aria-hidden="true" />
        {{ t("dashboard.logout") }}
      </button>
    </DashboardDrawer>

    <div class="flex flex-1">
      <!-- An account nobody has linked yet has no pages to go to. -->
      <aside v-if="producer" :class="['hidden shrink-0 border-e border-site-line bg-site-bg lg:block', collapsed ? 'w-[4.75rem]' : 'w-[17rem]']">
        <!-- At least as tall as the window under the top bar, so the contacts stay at its foot, and never scrolling
             by itself: it stays in view while it fits, and goes with the page on a window too low for it -->
        <DashboardNav
          ref="sidebar"
          :class="['min-h-[calc(100dvh-5rem)]', sidebarFits && 'sticky top-[4.5rem]']"
          :collapsed="collapsed"
          collapsible
          @toggle="collapsed = !collapsed"
        />
      </aside>
      <main id="main" class="min-w-0 flex-1 px-4 py-8 sm:px-8">
        <div class="mx-auto max-w-6xl">
          <slot />
        </div>
      </main>
    </div>
    <BrandStripe />
  </div>
</template>

<script lang="ts" setup>
import {
	useDebounceFn,
	useElementSize,
	useEventListener,
	useStorage,
	useWindowSize,
} from "@vueuse/core"
import { storeToRefs } from "pinia"
import { computed, ref, useTemplateRef, watch } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"
import LucideLogOut from "~icons/lucide/log-out"
import LucideMenu from "~icons/lucide/menu"

import BrandLogo from "@/components/brand/BrandLogo.vue"
import BrandStripe from "@/components/brand/BrandStripe.vue"
import DashboardDrawer from "@/components/dashboard/DashboardDrawer.vue"
import DashboardNav from "@/components/dashboard/DashboardNav.vue"
import NotificationBell from "@/components/dashboard/NotificationBell.vue"
import LanguageSwitcher from "@/components/layout/LanguageSwitcher.vue"
import ThemeToggle from "@/components/layout/ThemeToggle.vue"
import { useLocale } from "@/composables/useLocale"
import { CHANGED } from "@/services/http"
import { setLanguage } from "@/services/portal"
import { useDashboardStore } from "@/stores/dashboard"
import { useSessionStore } from "@/stores/session"
import { useUserStore } from "@/stores/user"
import type { LocaleCode } from "@/types"

const { t, locale } = useI18n()
const { home } = useLocale()
const session = useSessionStore()
const { producer } = storeToRefs(useUserStore())
const dashboard = useDashboardStore()
const { anythingWaits } = storeToRefs(dashboard)
const route = useRoute()
const menuOpen = ref(false)
// The sidebar at the side, collapsed to its icons or not, as the producer last left it on this device
const collapsed = useStorage("ozone-sidebar-collapsed", false)
// Whether the sidebar fits under the top bar (the 72 px it sticks at): a taller one would hide its foot if it stuck
const { height: sidebarHeight } = useElementSize(
	useTemplateRef("sidebar"),
	undefined,
	{ box: "border-box" },
)
const { height: windowHeight } = useWindowSize()
const sidebarFits = computed(
	() => sidebarHeight.value + 72 <= windowHeight.value,
)

// The overview again on every page, and after every change the producer makes on one: the menu's counts and dots
// follow what the producer just did
const reload = () => {
	if (producer.value) dashboard.load()
}
watch([() => route.path, producer], reload, { immediate: true })

// The language the producer reads the dashboard in, saved on their User so Frappe speaks it to them everywhere:
// Moyasar's checkout, the page after paying, the alerts (CON-Q120). Best effort: the page works without it
watch(
	[locale, producer],
	([lang]) => {
		if (producer.value) setLanguage(lang as LocaleCode).catch(() => {})
	},
	{ immediate: true },
)
useEventListener(window, CHANGED, useDebounceFn(reload, 300))

async function logOut() {
	await session.logout().catch(() => {})
	// A full load: the next visitor starts from a clean page (and a fresh CSRF token).
	window.location.assign(home.value)
}
</script>
