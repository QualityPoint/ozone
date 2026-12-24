<template>
  <!-- The identity's section label: a tab with two opposite corners rounded (they swap sides
       with the reading direction). Takes its text through the slot. -->
  <span
    :class="[
      'inline-flex rounded-ee-2xl rounded-ss-2xl px-5 py-1.5 text-caption font-bold',
      inverted ? 'bg-white text-brand-red' : 'bg-brand-red text-white',
    ]"
  >
    <slot />
  </span>
</template>

<script lang="ts" setup>
defineProps<{
	/** White with red text, on a red band. */
	inverted?: boolean
}>()
</script>
