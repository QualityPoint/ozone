<template>
  <section id="industries" class="bg-site-tint py-20">
    <div class="section">
      <BaseSectionHeading :tag="t('nav.industries')" :title="t('industries.title')" :intro="t('industries.intro')" />

      <ul class="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <BaseReveal v-for="(id, i) in industryIds" :key="id" as="li" :delay="i * 90">
          <BaseCard class="group h-full p-6 text-center transition motion-safe:hover:-translate-y-1">
            <span class="mx-auto grid size-16 place-items-center rounded-ee-3xl rounded-ss-3xl bg-brand-red/10 text-site-accent transition group-hover:bg-brand-red group-hover:text-white">
              <component :is="ICONS[id]" class="size-7" aria-hidden="true" />
            </span>
            <h3 class="mt-4 font-extrabold text-site-heading">{{ t(`industries.items.${id}.title`) }}</h3>
            <p class="mt-2 text-caption text-site-muted">{{ t(`industries.items.${id}.body`) }}</p>
          </BaseCard>
        </BaseReveal>
      </ul>
    </div>
  </section>
</template>

<script lang="ts" setup>
import type { Component } from "vue"
import { useI18n } from "vue-i18n"
import LucideBuilding2 from "~icons/lucide/building-2"
import LucideSignpost from "~icons/lucide/signpost"
import LucideStore from "~icons/lucide/store"
import LucideUtensilsCrossed from "~icons/lucide/utensils-crossed"

import BaseCard from "@/components/base/BaseCard.vue"
import BaseReveal from "@/components/base/BaseReveal.vue"
import BaseSectionHeading from "@/components/base/BaseSectionHeading.vue"
import { industryIds } from "@/config/site"
import type { IndustryId } from "@/types"

const ICONS: Record<IndustryId, Component> = {
	complexes: LucideBuilding2,
	restaurants: LucideUtensilsCrossed,
	shops: LucideStore,
	streets: LucideSignpost,
}

const { t } = useI18n()
</script>
