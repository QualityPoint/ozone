<template>
  <!-- Ozone's contacts at the foot of the sidebar (Mockup 03, option A), from Ozone Settings: one left empty there
       is left out, and the box with none. On a short window they are a row of icons; collapsed (Mockup 04), they
       open from one button. -->
  <template v-if="ways.length">
    <Popover v-if="collapsed" :placement="rtl ? 'left-end' : 'right-end'" :offset="8">
      <template #target="{ togglePopover, isOpen }">
        <button
          type="button"
          class="grid size-11 place-items-center rounded-xl text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red short:size-10"
          :aria-label="t('dashboard.nav.help.title')"
          :title="t('dashboard.nav.help.title')"
          :aria-expanded="isOpen"
          @click="togglePopover()"
        >
          <LucideCircleHelp class="size-5" aria-hidden="true" />
        </button>
      </template>
      <template #body>
        <div class="w-44 rounded-2xl border border-site-line bg-site-card p-2 shadow-card">
          <p class="px-2 py-1 text-caption font-extrabold text-site-heading">{{ t("dashboard.nav.help.title") }}</p>
          <ul>
            <li v-for="way in ways" :key="way.id">
              <a
                v-bind="way.link"
                class="flex items-center gap-2.5 rounded-xl px-2 py-1.5 text-caption font-bold text-site-heading hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red"
              >
                <component :is="way.icon" class="size-4 text-site-accent" aria-hidden="true" />
                {{ t(`dashboard.nav.help.${way.id}`) }}
              </a>
            </li>
          </ul>
        </div>
      </template>
    </Popover>

    <div v-else class="rounded-2xl border border-site-line bg-site-tint p-3 short:border-0 short:bg-transparent short:p-0">
      <p class="mb-2 text-caption font-extrabold text-site-heading short:sr-only">{{ t("dashboard.nav.help.title") }}</p>
      <ul class="flex gap-2 short:gap-1.5">
        <li v-for="way in ways" :key="way.id" class="flex-1 short:flex-none">
          <a
            v-bind="way.link"
            :title="t(`dashboard.nav.help.${way.id}`)"
            class="flex flex-col items-center gap-0.5 rounded-xl border border-site-line bg-site-card py-2 text-[0.6875rem] font-bold text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-red short:size-10 short:justify-center short:py-0"
          >
            <component :is="way.icon" class="size-[1.125rem] text-site-accent" aria-hidden="true" />
            <span class="short:sr-only">{{ t(`dashboard.nav.help.${way.id}`) }}</span>
          </a>
        </li>
      </ul>
    </div>
  </template>
</template>

<script lang="ts" setup>
import { Popover } from "frappe-ui"
import { computed } from "vue"
import { useI18n } from "vue-i18n"
import LucideCircleHelp from "~icons/lucide/circle-help"
import LucideMail from "~icons/lucide/mail"
import LucideMessageCircle from "~icons/lucide/message-circle"
import LucidePhone from "~icons/lucide/phone"

import { useLocale } from "@/composables/useLocale"
import { useSiteContact } from "@/composables/useSiteContact"

defineProps<{ collapsed?: boolean }>()

const { t } = useI18n()
const { rtl } = useLocale()
const contact = useSiteContact()

const ways = computed(() =>
	[
		{
			id: "whatsapp",
			href: contact.value.whatsappHref,
			icon: LucideMessageCircle,
		},
		{ id: "call", href: contact.value.phoneHref, icon: LucidePhone },
		{ id: "email", href: contact.value.emailHref, icon: LucideMail },
	].flatMap(({ id, href, icon }) => {
		if (!href) return []
		// WhatsApp is a website: it opens beside the portal
		const beside =
			id === "whatsapp" ? { target: "_blank", rel: "noopener" } : {}
		return [{ id, icon, link: { href, ...beside } }]
	}),
)
</script>
