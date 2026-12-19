<template>
  <!-- A request that moved on, opened (Mockup 14 Board 3; CON-P021 rule 2, CON-Q136, task CON-S032): what it became,
       what it asked for and its conversation with Ozone's team, all read only: the thread has no answer box. -->
  <div class="mt-4">
    <BaseNotice v-if="failed">{{ failed }}</BaseNotice>
    <p v-else-if="!detail" class="text-caption text-site-muted">{{ t("dashboard.requests.loading") }}</p>
    <template v-else>
      <BaseNotice kind="neutral">
        <span class="flex flex-wrap items-center justify-between gap-3">
          <span>
            <template v-if="detail.became">
              {{ t(detail.became.doctype === "Service Contract" ? "dashboard.requests.moved.becameContract" : "dashboard.requests.moved.becameQuotation") }}
              <b dir="ltr">{{ detail.became.name }}</b>{{ " " }}<template v-if="detail.became.date"
                >{{ t("dashboard.requests.moved.on") }} {{ formatDate(detail.became.date, locale as LocaleCode) }}</template
              >{{ t("dashboard.requests.fullStop") }}
              {{ t(detail.became.doctype === "Service Contract" ? "dashboard.requests.moved.followContract" : "dashboard.requests.moved.followQuotation") }}
            </template>
            <template v-else>{{ t("dashboard.requests.moved.preparing") }}</template>
          </span>
          <RouterLink
            v-if="detail.became"
            :to="becameLink(detail.became, locale as LocaleCode)"
            class="inline-flex items-center gap-1.5 rounded-full bg-brand-green px-4 py-1.5 text-label font-bold text-white hover:bg-brand-green-700"
          >
            {{ t(becameLabel(detail.became)) }}
            <LucideArrowRight class="size-3.5 rtl:-scale-x-100" aria-hidden="true" />
          </RouterLink>
        </span>
      </BaseNotice>

      <dl class="mt-4 grid grid-cols-[auto_1fr] gap-x-5 gap-y-1.5 text-body">
        <dt class="text-site-muted">{{ t("dashboard.requests.facility") }}</dt>
        <dd class="font-bold text-site-heading">{{ detail.facility_title }}</dd>
        <dt class="text-site-muted">{{ t("dashboard.requests.service") }}</dt>
        <dd class="font-bold text-site-heading">{{ detail.service_title }}</dd>
        <template v-if="detail.summary.start_date">
          <dt class="text-site-muted">{{ t("dashboard.requests.moved.period") }}</dt>
          <dd class="font-bold text-site-heading">
            {{ formatDate(detail.summary.start_date, locale as LocaleCode) }}<template v-if="detail.summary.end_date">
              – {{ formatDate(detail.summary.end_date, locale as LocaleCode) }}</template
            >
          </dd>
        </template>
        <template v-if="detail.summary.measurement.length">
          <dt class="text-site-muted">{{ t("dashboard.requests.measurement") }}</dt>
          <dd class="font-bold text-site-heading">
            <span v-for="(part, index) in detail.summary.measurement" :key="part.uom"
              ><template v-if="index"> · </template>{{ part.uom }} <span dir="ltr">{{ formatNumber(part.value, 2) }}</span></span
            >
          </dd>
        </template>
        <template v-if="detail.summary.wastes.length">
          <dt class="text-site-muted">{{ t("dashboard.requests.wastes") }}</dt>
          <dd class="font-bold text-site-heading">
            <span v-for="row in detail.summary.wastes" :key="row.waste_type" class="block">
              {{ row.waste_type }}<template v-if="row.wastes.length">: {{ list(row.wastes) }}</template>
            </span>
          </dd>
        </template>
      </dl>

      <CommentThread :load="thread" />
    </template>
  </div>
</template>

<script lang="ts" setup>
import { onMounted, ref } from "vue"
import { useI18n } from "vue-i18n"
import LucideArrowRight from "~icons/lucide/arrow-right"

import BaseNotice from "@/components/base/BaseNotice.vue"
import CommentThread from "@/components/dashboard/CommentThread.vue"
import { refusal } from "@/composables/useFormSubmit"
import { type RequestDetail, getServiceRequest } from "@/services/portal"
import type { LocaleCode } from "@/types"
import { becameLabel, becameLink } from "@/utils/became"
import { formatDate, formatNumber } from "@/utils/format"

const props = defineProps<{ name: string }>()
const { t, locale } = useI18n()
const detail = ref<RequestDetail | null>(null)
const failed = ref("")

/** The thread opens on the comments already loaded, then reads them again on each of CommentThread's refreshes. */
let loaded = false
async function thread(): Promise<RequestDetail> {
	if (!loaded && detail.value) {
		loaded = true
		return detail.value
	}
	detail.value = await getServiceRequest(props.name)
	return detail.value
}

/** Wastes as each language lists them: "Food Waste, Cardboard" / "مخلفات الطعام، الكرتون". */
function list(items: string[]): string {
	return new Intl.ListFormat(locale.value, { type: "unit" }).format(items)
}

onMounted(async () => {
	try {
		detail.value = await getServiceRequest(props.name)
	} catch (error) {
		failed.value = refusal(error, t)
	}
})
</script>
