<template>
  <!-- Quotations (ozone/portal/quotations.py: get_quotations): one record for each quotation Ozone's team
       has sent for a request, and one for a request whose quotation is still being prepared. They show in a
       grid or a list (ViewSwitch, Mockup 14 Board 4). A quotation opens (QuotationPanel) on the amount, the
       collection, the waste report, the answer and the conversation; its Accept, revision and reject
       buttons open it on that answer. A request that ended with its quotation (Rejected or Expired) stays
       listed, its reason or Valid Till shown. -->
  <section>
    <DashboardHeading :eyebrow="t('dashboard.nav.groups.operations')" :title="t('dashboard.nav.quotations')" :intro="t('dashboard.quotations.intro')">
      <ViewSwitch :view="view" @choose="choose" />
    </DashboardHeading>
    <BaseNotice v-if="failed" class="mt-8">{{ t("dashboard.loadFailed") }}</BaseNotice>
    <p v-else-if="!requests" class="mt-8 text-site-muted">{{ t("dashboard.requests.loading") }}</p>
    <p v-else-if="!requests.length" class="mt-8 text-site-muted">
      {{ t("dashboard.quotations.none") }}
      <RouterLink :to="requestsLink" class="font-bold text-brand-green underline dark:text-brand-leaf">{{ t("dashboard.nav.requests") }}</RouterLink>
    </p>

    <RecordList
      v-else
      class="mt-8"
      :view="view"
      :columns="[
        t('dashboard.quotations.columns.quotation'),
        t('dashboard.quotations.columns.amount'),
        t('dashboard.quotations.columns.status'),
        t('dashboard.quotations.columns.actions'),
      ]"
    >
      <RecordCard
        v-for="{ key, request, quotation } in records"
        :id="quotation ? `quotation-${quotation.name}` : undefined"
        :key="key"
        :view="view"
        height="h-[20rem]"
        :expanded="Boolean(panels[key])"
        :muted="Boolean(quotation && isClosed(quotation))"
        :highlight="highlightOf(quotation)"
      >
        <template #icon><LucideReceipt class="size-5" aria-hidden="true" /></template>
        <template #title>
          <p class="line-clamp-2 font-extrabold text-site-heading">{{ request.service_title }}</p>
          <p class="mt-0.5 text-caption text-site-muted">
            {{ request.facility_title }} · <span dir="ltr" class="whitespace-nowrap">{{ quotation?.name ?? request.name }}</span>
          </p>
          <p v-if="quotation?.valid_till" class="mt-0.5 text-caption text-site-muted">
            {{ t("dashboard.quotations.validTill") }} {{ formatDate(quotation.valid_till, locale as LocaleCode) }}
          </p>
        </template>
        <template #extra>
          <p v-if="quotation" class="font-extrabold text-site-heading">{{ formatMoney(quotation.grand_total, quotation.currency, locale) }}</p>
        </template>
        <template #badge>
          <span :class="['rounded-full px-3 py-1 text-label font-bold', statusBadge(quotation?.status_color ?? request.status_color)]">
            {{ quotation ? t(`dashboard.quotations.status.${statusKey(quotation.status)}`) : request.status_label }}
          </span>
        </template>
        <template v-if="notes(request, quotation)" #third>
          <!-- A closed one that ended: why it was rejected (Mockup 07 Board 1, CON-Q037), or why it is still here -->
          <p v-if="quotation?.status === 'Rejected' && quotation.reason" class="line-clamp-2 text-caption text-site-text">
            <span class="font-bold text-site-heading">{{ t("dashboard.quotations.reason") }}</span>
            <q class="ms-2">{{ quotation.reason }}</q>
          </p>
          <p v-if="request.status === 'Withdrawn' || request.status === 'Expired'" class="text-caption text-site-muted">
            {{ t("dashboard.quotations.keptAfterEnd") }} ({{ request.status_label }})
          </p>
          <p v-if="quotation?.preparing" class="text-caption text-site-muted">{{ t("dashboard.quotations.submitted.preparingContract") }}</p>
          <p v-if="!quotation" class="flex items-center gap-2 text-caption text-site-muted">
            <LucideHourglass class="size-4 shrink-0" aria-hidden="true" />
            {{ t("dashboard.quotations.preparing") }}
          </p>
        </template>
        <template #actions>
          <template v-if="quotation">
            <!-- Waiting for the producer's answer: each button opens the quotation on it -->
            <template v-if="quotation.can_decide">
              <button type="button" :class="primaryButton" @click="answer(quotation, 'Accepted')">
                <LucideCheck class="size-3.5" aria-hidden="true" />
                {{ t("dashboard.quotations.accept") }}
              </button>
              <button type="button" :class="outlineButton" @click="answer(quotation, 'Revision Requested')">
                <LucidePencil class="size-3.5" aria-hidden="true" />
                {{ t("dashboard.quotations.revise") }}
              </button>
              <button type="button" :class="outlineButton" @click="answer(quotation, 'Rejected')">
                <LucideX class="size-3.5" aria-hidden="true" />
                {{ t("dashboard.quotations.reject") }}
              </button>
            </template>
            <span v-else-if="isClosed(quotation)" class="inline-flex items-center gap-1 text-label font-bold text-site-muted">
              <LucideLock class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.requests.moved.readOnly") }}
            </span>
            <RouterLink
              v-if="quotation.contract"
              :to="becameLink(contractOf(quotation), locale as LocaleCode)"
              :class="outlineButton"
            >
              {{ t("dashboard.requests.moved.openContract") }} <span dir="ltr">{{ quotation.contract }}</span>
              <LucideArrowRight class="size-3.5 rtl:-scale-x-100" aria-hidden="true" />
            </RouterLink>
            <button
              type="button"
              :class="outlineButton"
              :aria-expanded="Boolean(panels[key])"
              @click="toggle(key)"
            >
              {{ t("dashboard.quotations.view") }}
              <LucideChevronDown :class="['size-3.5 transition', panels[key] ? 'rotate-180' : '']" aria-hidden="true" />
            </button>
          </template>
        </template>

        <QuotationPanel
          v-if="quotation && panels[key]"
          :name="quotation.name"
          :start="starts[key]"
          @decided="(detail) => answered(quotation, detail)"
        />
      </RecordCard>
    </RecordList>
  </section>
</template>

<script lang="ts" setup>
import { computed, nextTick, onMounted, reactive, ref } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"
import LucideArrowRight from "~icons/lucide/arrow-right"
import LucideCheck from "~icons/lucide/check"
import LucideChevronDown from "~icons/lucide/chevron-down"
import LucideHourglass from "~icons/lucide/hourglass"
import LucideLock from "~icons/lucide/lock"
import LucidePencil from "~icons/lucide/pencil"
import LucideReceipt from "~icons/lucide/receipt"
import LucideX from "~icons/lucide/x"

import BaseNotice from "@/components/base/BaseNotice.vue"
import DashboardHeading from "@/components/dashboard/DashboardHeading.vue"
import QuotationPanel from "@/components/dashboard/QuotationPanel.vue"
import RecordCard from "@/components/dashboard/RecordCard.vue"
import RecordList from "@/components/dashboard/RecordList.vue"
import ViewSwitch from "@/components/dashboard/ViewSwitch.vue"
import { outlineButton, primaryButton } from "@/components/dashboard/rowButtons"
import { useRecordView } from "@/composables/useRecordView"
import { dashboardPath, localePath } from "@/config/site"
import {
	type Became,
	type QuotationDecision,
	type QuotationDetail,
	type QuotationSummary,
	type ServiceRequest,
	getQuotations,
} from "@/services/portal"
import type { LocaleCode } from "@/types"
import { becameLink } from "@/utils/became"
import { formatDate, formatMoney } from "@/utils/format"
import { statusKey } from "@/utils/quotation"
import { statusBadge } from "@/utils/status"

const { t, locale } = useI18n()
const route = useRoute()
const { view, choose } = useRecordView("quotations")
const requests = ref<ServiceRequest[] | null>(null)
const failed = ref(false)
const requestsLink = computed(() =>
	localePath(`${dashboardPath}/requests`, locale.value as LocaleCode),
)

/** The page's records: each quotation, and each request still waiting for one. */
const records = computed(() =>
	(requests.value ?? []).flatMap((request) =>
		request.quotations.length
			? request.quotations.map((quotation) => ({
					key: quotation.name,
					request,
					quotation: quotation as QuotationSummary | null,
				}))
			: [{ key: request.name, request, quotation: null }],
	),
)

// The quotation a request's "Open quotation" landed on (`?open=`), opened and highlighted (task CON-S032)
const landed = ref<string | null>(null)

onMounted(async () => {
	try {
		requests.value = await getQuotations()
	} catch {
		failed.value = true
		return
	}
	const open = route.query.open
	if (
		typeof open === "string" &&
		records.value.some((record) => record.quotation?.name === open)
	) {
		landed.value = open
		panels[open] = true
		await nextTick()
		document
			.getElementById(`quotation-${open}`)
			?.scrollIntoView({ block: "center", behavior: "smooth" })
	}
})

/** Moved on or ended: nothing to answer (Mockup 14 Board 4's "Read only"). */
function isClosed(quotation: QuotationSummary): boolean {
	return (
		Boolean(quotation.read_only) ||
		quotation.status === "Rejected" ||
		quotation.status === "Expired"
	)
}

function highlightOf(quotation: QuotationSummary | null): string {
	if (quotation && landed.value === quotation.name)
		return "ring-2 ring-brand-leaf ring-offset-2 ring-offset-site-bg"
	return quotation?.can_decide ? "ring-2 ring-brand-red/60" : ""
}

/** Whether the card's third column says anything. */
function notes(
	request: ServiceRequest,
	quotation: QuotationSummary | null,
): boolean {
	return Boolean(
		!quotation ||
			quotation.preparing ||
			(quotation.status === "Rejected" && quotation.reason) ||
			request.status === "Withdrawn" ||
			request.status === "Expired",
	)
}

/** The contract a submitted quotation became, as a request's `became` names it. */
function contractOf(quotation: QuotationSummary): Became {
	return {
		doctype: "Service Contract",
		name: quotation.contract as string,
		date: quotation.contract_date,
	}
}

// The open quotations, and the answer each was opened on.
const panels = reactive<Record<string, boolean>>({})
const starts = reactive<Record<string, { decision: QuotationDecision }>>({})

function toggle(key: string) {
	panels[key] = !panels[key]
	delete starts[key]
}

function answer(quotation: QuotationSummary, decision: QuotationDecision) {
	starts[quotation.name] = { decision }
	panels[quotation.name] = true
}

/** An answer given (here or elsewhere): the quotation shows its new status, and stays open. */
function answered(quotation: QuotationSummary, detail: QuotationDetail) {
	panels[quotation.name] = true
	delete starts[quotation.name]
	quotation.status = detail.status
	quotation.status_color = detail.status_color
	quotation.can_decide = detail.can_decide
	quotation.reason = detail.reason
}
</script>
