<template>
  <!-- Rounded titles: a quiet outline, or a filled red pill. -->
  <span
    :class="[
      'inline-flex items-center gap-2 rounded-full font-bold',
      size === 'sm' ? 'px-3 py-0.5 text-label' : 'px-5 py-2 text-body',
      variants[variant],
    ]"
  >
    <slot />
  </span>
</template>

<script lang="ts" setup>
withDefaults(
	defineProps<{
		variant?: "outline" | "solid"
		size?: "sm" | "md"
	}>(),
	{
		variant: "outline",
		size: "md",
	},
)

const variants = {
	outline: "border border-site-line bg-site-card text-site-heading",
	solid: "bg-brand-red text-white",
} as const
</script>
