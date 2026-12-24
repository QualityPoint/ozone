<template>
  <section id="contact" class="relative isolate overflow-hidden bg-site-tint py-20">
    <BrandMark class="-bottom-36 -start-24 -z-10 w-[22rem]" />
    <BaseReveal class="section text-center">
      <BaseSectionTag>{{ t("nav.contact") }}</BaseSectionTag>
      <h2 class="mx-auto mt-5 max-w-2xl text-heading font-extrabold text-site-heading sm:text-heading-lg">{{ t("contact.title") }}</h2>
      <p class="mx-auto mt-4 max-w-xl text-body-lg text-site-muted">{{ t("contact.text") }}</p>
      <!-- From Ozone Settings: each channel shows only when it is filled in, the first filled. -->
      <div v-if="actions.length" class="mt-8 flex flex-wrap justify-center gap-3">
        <BaseButton v-for="(action, i) in actions" :key="action.href" :href="action.href" :variant="i ? 'outline' : 'primary'">
          <component :is="action.icon" class="size-4" aria-hidden="true" />
          {{ action.label }}
        </BaseButton>
      </div>
    </BaseReveal>
  </section>
</template>

<script lang="ts" setup>
import { type Component, computed } from "vue"
import { useI18n } from "vue-i18n"
import LucideMail from "~icons/lucide/mail"
import LucideMessageCircle from "~icons/lucide/message-circle"
import LucidePhone from "~icons/lucide/phone"

import BaseButton from "@/components/base/BaseButton.vue"
import BaseReveal from "@/components/base/BaseReveal.vue"
import BaseSectionTag from "@/components/base/BaseSectionTag.vue"
import BrandMark from "@/components/brand/BrandMark.vue"
import { useSiteContact } from "@/composables/useSiteContact"

const { t } = useI18n()
const contact = useSiteContact()

interface Action {
	href: string
	label: string
	icon: Component
}

const actions = computed(() => {
	const c = contact.value
	const all: (Action | null)[] = [
		c.phoneHref
			? { href: c.phoneHref, label: t("contact.call"), icon: LucidePhone }
			: null,
		c.whatsappHref
			? {
					href: c.whatsappHref,
					label: t("contact.whatsapp"),
					icon: LucideMessageCircle,
				}
			: null,
		c.emailHref
			? { href: c.emailHref, label: t("contact.email"), icon: LucideMail }
			: null,
	]
	return all.filter((action): action is Action => !!action)
})
</script>
