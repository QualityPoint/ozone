<template>
  <section class="relative isolate overflow-hidden">
    <div class="brand-rings absolute inset-0 -z-10" aria-hidden="true" />
    <BrandMark class="-end-20 -top-16 -z-10 w-56 sm:-end-32 sm:-top-28 sm:w-[26rem]" />
    <div class="section grid items-center gap-10 py-10 lg:grid-cols-[1fr_1.05fr] lg:py-16">
      <div>
        <BaseSectionTag>{{ t("brand.name") }}</BaseSectionTag>
        <!-- Alexandria is wide: the slogan keeps to two lines at these sizes. -->
        <h1 class="mt-6 text-balance text-heading font-extrabold !leading-snug text-site-heading sm:text-heading-lg rtl:xl:text-[2.75rem]">{{ t("hero.title") }}</h1>
        <p class="mt-5 max-w-xl text-body-lg text-site-muted">{{ t("brand.about") }}</p>
        <!-- On phones the items wrap (English needs two lines), so the pill becomes a rounded box. -->
        <BasePill class="mt-6 max-sm:rounded-2xl">
          <BrandTagline class="text-caption" />
        </BasePill>
        <div class="mt-8 flex flex-wrap gap-3">
          <BaseButton :to="sectionLink('contact')">{{ t("hero.primaryCta") }}</BaseButton>
          <BaseButton :to="sectionLink('services')" variant="outline">{{ t("hero.secondaryCta") }}</BaseButton>
        </div>
      </div>

      <!-- Framed like the identity's tab: two opposite corners rounded wide. -->
      <img
        :src="photo"
        :alt="t('hero.imageAlt')"
        width="1280"
        height="911"
        fetchpriority="high"
        decoding="async"
        class="brand-art aspect-[4/3] w-full rounded-ee-[5rem] rounded-es-3xl rounded-se-3xl rounded-ss-[5rem] border-b-8 border-brand-red object-cover shadow-card lg:rounded-ee-[8rem] lg:rounded-ss-[8rem]"
      />
    </div>
    <BrandStripe />
  </section>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"

import photo from "@/assets/images/hero-photo.webp"
import BaseButton from "@/components/base/BaseButton.vue"
import BasePill from "@/components/base/BasePill.vue"
import BaseSectionTag from "@/components/base/BaseSectionTag.vue"
import BrandMark from "@/components/brand/BrandMark.vue"
import BrandStripe from "@/components/brand/BrandStripe.vue"
import BrandTagline from "@/components/brand/BrandTagline.vue"
import { useLocale } from "@/composables/useLocale"

const { t } = useI18n()
const { sectionLink } = useLocale()
</script>
