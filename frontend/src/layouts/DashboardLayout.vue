<template>
  <!-- The producer's dashboard (docs/producer_dashboard/frontend.md): a top bar with the logo, the
       producer's name and the controls; the pages menu at the side on desktop and as a scrolling
       row under the top bar on phones; the page on the site's tint. The overview (stores/dashboard)
       is loaded again on each page and after each change (services/http: CHANGED), for the menu's counts. -->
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
        <div class="flex min-w-0 items-center gap-3">
          <RouterLink :to="home" :aria-label="t('a11y.home')" class="shrink-0">
            <BrandLogo :height="48" class="max-sm:!w-[96px] max-sm:!h-auto" />
          </RouterLink>
          <p v-if="producer" class="hidden min-w-0 truncate border-s border-site-line ps-3 text-caption font-bold text-site-heading sm:block">
            {{ producer.title }}
          </p>
        </div>
        <div class="flex items-center gap-1">
          <NotificationBell v-if="producer" />
          <ThemeToggle />
          <LanguageSwitcher />
          <button
            type="button"
            class="grid size-10 place-items-center rounded-xl text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red"
            :aria-label="t('dashboard.logout')"
            :title="t('dashboard.logout')"
            @click="logOut"
          >
            <LucideLogOut class="size-5 rtl:-scale-x-100" aria-hidden="true" />
          </button>
        </div>
      </div>
      <DashboardNav v-if="producer" class="overflow-x-auto px-4 pb-3 lg:hidden" horizontal />
    </header>

    <div class="flex flex-1">
      <!-- An account nobody has linked yet has no pages to go to. -->
      <aside v-if="producer" class="hidden w-64 shrink-0 border-e border-site-line bg-site-bg lg:block">
        <DashboardNav class="sticky top-[4.5rem] p-4" />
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
import { useDebounceFn, useEventListener } from "@vueuse/core"
import { storeToRefs } from "pinia"
import { watch } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"
import LucideLogOut from "~icons/lucide/log-out"

import BrandLogo from "@/components/brand/BrandLogo.vue"
import BrandStripe from "@/components/brand/BrandStripe.vue"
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
const route = useRoute()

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
