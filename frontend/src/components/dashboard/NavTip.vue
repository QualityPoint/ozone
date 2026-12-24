<template>
  <!-- What a collapsed sidebar's icon says on hover or focus (Mockup 04): its name, and the line under it. -->
  <div class="rounded-xl bg-brand-ink px-3 py-1.5 text-caption font-bold text-white shadow-card dark:bg-brand-silver-100 dark:text-brand-ink">
    {{ label }}
    <span
      v-if="hint"
      :class="['block text-label font-medium', hint.tone === 'amber' ? 'text-amber-300 dark:text-amber-700' : 'text-brand-silver dark:text-brand-red']"
    >
      {{ hint.text }}
    </span>
  </div>
</template>

<script lang="ts" setup>
import type { JourneyHint } from "@/utils/journey"

defineProps<{
	label: string
	hint?: { text: string; tone: JourneyHint["tone"] }
}>()
</script>
