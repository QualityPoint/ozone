<template>
  <!-- A form's result above it: an error (announced at once, role=alert) in the brand red, or a
       success (role=status) in green. Or where a record stands (role=status): waiting on someone, in amber
       (`warning`), or over, in the site's own tint (`neutral`). The text comes translated, in the slot. -->
  <p
    :role="kind === 'error' ? 'alert' : 'status'"
    :class="[
      'flex items-start gap-3 rounded-2xl border-s-4 p-4 text-caption leading-relaxed text-site-text',
      KINDS[kind],
    ]"
  >
    <LucideCircleAlert v-if="kind === 'error'" class="mt-0.5 size-5 shrink-0 text-brand-red dark:text-brand-red-300" aria-hidden="true" />
    <LucideCircleCheck v-else-if="kind === 'success'" class="mt-0.5 size-5 shrink-0 text-green-700 dark:text-green-300" aria-hidden="true" />
    <LucideInfo v-else :class="['mt-0.5 size-5 shrink-0', kind === 'warning' ? 'text-amber-600 dark:text-amber-300' : 'text-site-muted']" aria-hidden="true" />
    <span><slot /></span>
  </p>
</template>

<script lang="ts" setup>
import LucideCircleAlert from "~icons/lucide/circle-alert"
import LucideCircleCheck from "~icons/lucide/circle-check"
import LucideInfo from "~icons/lucide/info"

const KINDS = {
	error: "border-brand-red bg-brand-red/10",
	success:
		"border-green-300 bg-green-50 dark:border-green-700 dark:bg-green-900/30",
	// As the Contracts page's notice: frappe-ui's palette stops at 900
	warning:
		"border-amber-300 bg-amber-50 dark:border-amber-700 dark:bg-amber-900/30",
	neutral: "border-site-line bg-site-hover",
} as const

withDefaults(defineProps<{ kind?: keyof typeof KINDS }>(), { kind: "error" })
</script>
