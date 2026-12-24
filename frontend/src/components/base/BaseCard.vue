<template>
  <!-- A card with a soft shadow. nativeTag: `as` is always the native element. -->
  <component :is="nativeTag(as)" class="rounded-2xl border border-site-line bg-site-card shadow-card">
    <slot />
  </component>
</template>

<script lang="ts" setup>
import { nativeTag } from "./nativeTag"

withDefaults(defineProps<{ as?: string }>(), { as: "div" })
</script>
