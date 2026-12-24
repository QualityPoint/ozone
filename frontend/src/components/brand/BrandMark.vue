<template>
  <!-- The identity's mark, large and faded, to bleed off a section's corner. Decorative: the
       parent places and sizes it, and clips it. -->
  <img :src="white ? markWhite : mark" alt="" aria-hidden="true" class="brand-art pointer-events-none absolute select-none opacity-[0.09]" />
</template>

<script lang="ts" setup>
import mark from "@/assets/brand/mark-color.svg"
import markWhite from "@/assets/brand/mark-white.svg"

defineProps<{
	/** The white mark, on red. */
	white?: boolean
}>()
</script>
