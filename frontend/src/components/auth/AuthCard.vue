<template>
  <!-- A login form: the red section tag, the title, the result notice, the form (slot) and a
       footer link under it. -->
  <div>
    <BaseSectionTag>{{ t("auth.tag") }}</BaseSectionTag>
    <h1 class="mt-4 text-heading font-extrabold text-site-heading">{{ title }}</h1>
    <p v-if="subtitle" class="mt-1 text-site-muted">{{ subtitle }}</p>

    <BaseNotice v-if="notice" :kind="notice.kind" class="mt-6">{{ notice.text }}</BaseNotice>

    <div class="mt-6">
      <slot />
    </div>

    <p v-if="$slots.footer" class="mt-5 text-center text-caption">
      <slot name="footer" />
    </p>
  </div>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"

import BaseNotice from "@/components/base/BaseNotice.vue"
import BaseSectionTag from "@/components/base/BaseSectionTag.vue"
import type { AuthNotice } from "./authHelpers"

defineProps<{
	title: string
	subtitle?: string
	/** Result message above the form; errors are announced at once (role=alert). */
	notice?: AuthNotice | null
}>()

const { t } = useI18n()
</script>
