<template>
  <!-- A dashboard page's title, straight on the page: the red section tag (an optional line
       above), the title, an intro and its `actions`, and at the end the default slot: the page's
       main action, or the overview's next step. -->
  <header class="dash-rise flex flex-wrap items-center justify-between gap-6">
    <!-- It gives way to the slot, so the two sit side by side where both fit -->
    <div class="min-w-0 max-w-2xl flex-1 basis-80">
      <BaseSectionTag v-if="eyebrow" class="mb-3">{{ eyebrow }}</BaseSectionTag>
      <h1 class="text-heading font-extrabold text-site-heading">{{ title }}</h1>
      <p v-if="intro" class="mt-2 text-site-muted">{{ intro }}</p>
      <div v-if="$slots.actions" class="mt-5 flex flex-wrap gap-3">
        <slot name="actions" />
      </div>
    </div>
    <slot />
  </header>
</template>

<script lang="ts" setup>
import BaseSectionTag from "@/components/base/BaseSectionTag.vue"

defineProps<{ title: string; intro?: string; eyebrow?: string }>()
</script>
