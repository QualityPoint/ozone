<template>
  <!-- The login pages: the form on the start side; on desktop a red panel with the slogan fills
       the other. On phones the panel becomes a red strip above the form. -->
  <div class="relative grid min-h-screen lg:grid-cols-2">
    <a
      href="#main"
      class="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-site-bg focus:px-4 focus:py-2 focus:font-bold focus:text-site-heading focus:shadow-card"
    >
      {{ t("a11y.skipToContent") }}
    </a>

    <div class="flex min-w-0 flex-col">
      <div class="relative h-28 overflow-hidden bg-gradient-to-br from-brand-red to-brand-deep lg:hidden" aria-hidden="true">
        <BrandMark white class="-end-12 -top-10 w-56 !opacity-[0.22]" />
      </div>

      <header class="flex justify-end gap-1 px-4 pt-4 sm:gap-2 sm:px-8">
        <ThemeToggle />
        <LanguageSwitcher />
      </header>

      <main id="main" class="flex flex-1 items-center justify-center px-4 py-8 sm:px-8">
        <div class="w-full max-w-sm">
          <RouterLink :to="home" :aria-label="t('a11y.home')" class="mx-auto mb-7 block w-fit lg:mx-0">
            <BrandLogo :height="60" />
          </RouterLink>
          <slot />
        </div>
      </main>

      <p class="pb-6 text-center">
        <RouterLink
          :to="home"
          class="inline-flex items-center gap-2 rounded-xl px-3 py-2 text-caption font-bold text-site-muted transition hover:bg-site-hover hover:text-site-heading"
        >
          <LucideArrowLeft class="size-4 rtl:-scale-x-100" aria-hidden="true" />
          {{ t("auth.backToSite") }}
        </RouterLink>
      </p>
    </div>

    <div class="relative isolate hidden flex-col justify-end overflow-hidden bg-gradient-to-br from-brand-red to-brand-deep p-16 text-white lg:flex" aria-hidden="true">
      <div class="brand-rings absolute inset-0 -z-10 text-white" />
      <BrandMark white class="-end-36 -top-24 -z-10 w-[35rem] !opacity-[0.16]" />
      <p class="text-balance text-heading-lg font-extrabold !leading-snug">{{ t("hero.title") }}</p>
      <p class="mt-4 max-w-md text-body-lg text-white/90">{{ t("auth.panel") }}</p>
      <BrandTagline class="mt-6 self-start rounded-full border border-white/40 px-5 py-2 text-caption [&>span[aria-hidden]]:bg-white" />
    </div>
  </div>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"
import LucideArrowLeft from "~icons/lucide/arrow-left"

import BrandLogo from "@/components/brand/BrandLogo.vue"
import BrandMark from "@/components/brand/BrandMark.vue"
import BrandTagline from "@/components/brand/BrandTagline.vue"
import LanguageSwitcher from "@/components/layout/LanguageSwitcher.vue"
import ThemeToggle from "@/components/layout/ThemeToggle.vue"
import { useLocale } from "@/composables/useLocale"

const { t } = useI18n()
const { home } = useLocale()
</script>
