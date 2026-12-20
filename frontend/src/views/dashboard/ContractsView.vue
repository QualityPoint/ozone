<template>
  <!-- Contracts (ozone/portal/contracts.py): each quotation the producer accepted that Ozone's team has
       submitted, with the Service Contract that follows it ("being prepared" until the team issues it),
       and any other contract of the producer's Customer. They are filtered by facility and status and show in
       a grid or a list (Mockup 14 Boards 5, 8); a record's payment, transfer form and quotation details open below it
       (`expanded`). Each contract opens as it prints (ContractDocument), and an issued one waiting for the
       producer's signature is signed there. One Awaiting Payment is paid online through Moyasar's checkout
       when offered (usePayOnline; CON-S027) and takes the report of a bank transfer (TransferForm;
       CON-S019, Mockup 11). `?sign=<contract>` opens it to sign, and `?pay=<contract>` lands on its payment
       panel when Pay online is offered, else opens its transfer form (the overview's next steps,
       CON-Q117). A contract Ozone's team offers (a draft that prices itself, a renewal among them) is answered
       here, its card ringed and open from the start while it awaits the answer: accept, ask for a revision or reject
       (ContractOffer, OfferAnswer; Mockup 13, task CON-S020). -->
  <section>
    <DashboardHeading :eyebrow="t('dashboard.nav.groups.operations')" :title="t('dashboard.nav.contracts')" :intro="t('dashboard.contracts.intro')" />
    <p
      v-if="justSigned"
      class="mt-8 flex items-center gap-2 rounded-2xl bg-brand-green/10 px-4 py-3 font-bold text-brand-green dark:text-brand-leaf"
      role="status"
    >
      <LucideBadgeCheck class="size-5" aria-hidden="true" />
      {{ t("dashboard.contracts.sign.done") }}
    </p>
    <BaseNotice v-if="failed" class="mt-8">{{ t("dashboard.loadFailed") }}</BaseNotice>
    <p v-else-if="!entries" class="mt-8 text-site-muted">{{ t("dashboard.requests.loading") }}</p>
    <p v-else-if="!entries.length" class="mt-8 text-site-muted">
      {{ t("dashboard.contracts.none") }}
      <RouterLink :to="quotationsLink" class="font-bold text-brand-green underline dark:text-brand-leaf">{{ t("dashboard.nav.quotations") }}</RouterLink>
    </p>

    <RecordFilters
      v-if="entries?.length"
      v-model:facility="filters.facility"
      v-model:status="filters.status"
      class="mt-8"
      :facilities="options?.facilities ?? []"
      :statuses="statuses"
      :view="view"
      @choose="choose"
    />
    <NoMatches v-if="entries?.length && !shown.length" class="mt-6" @clear="clear" />

    <RecordList
      v-if="shown.length"
      class="mt-6"
      :view="view"
      :columns="[
        t('dashboard.contracts.columns.contract'),
        t('dashboard.contracts.columns.amount'),
        t('dashboard.contracts.columns.status'),
        t('dashboard.contracts.columns.actions'),
      ]"
    >
      <RecordCard
        v-for="entry in shown"
        :id="entry.contract ? `contract-${entry.contract.name}` : undefined"
        :key="keyOf(entry)"
        :view="view"
        height="h-[28rem]"
        :expanded="isExpanded(entry)"
        :highlight="highlightOf(entry)"
      >
        <template #icon><LucideHandshake class="size-5" aria-hidden="true" /></template>
        <template #title>
          <p class="line-clamp-2 font-extrabold text-site-heading">{{ entry.service_title || entry.contract?.name }}</p>
          <p class="mt-0.5 text-caption text-site-muted">
            <template v-if="entry.facility_title">{{ entry.facility_title }} · </template>
            <span dir="ltr" class="whitespace-nowrap">{{ entry.contract?.name ?? entry.quotation }}</span>
            <template v-if="entry.contract?.offer?.renewal_of"> · {{ t("dashboard.contracts.offer.renews") }} <span dir="ltr" class="whitespace-nowrap">{{ entry.contract.offer.renewal_of }}</span></template>
          </p>
          <p v-if="entry.start_date" class="mt-1 text-caption text-site-muted">
            {{ formatDate(entry.start_date, locale as LocaleCode) }}<template v-if="entry.end_date"> – {{ formatDate(entry.end_date, locale as LocaleCode) }}</template>
          </p>
          <p v-if="entry.contract?.signed" class="mt-1 line-clamp-2 text-caption font-bold text-brand-green dark:text-brand-leaf">
            <LucideBadgeCheck class="inline size-4" aria-hidden="true" />
            {{ t("dashboard.contracts.sign.signedBy") }} {{ entry.contract.signed.signee }}
            <template v-if="entry.contract.signed.signed_on">· <span dir="ltr">{{ formatDateTime(entry.contract.signed.signed_on, locale as LocaleCode) }}</span></template>
          </p>
          <p v-else-if="entry.contract?.can_sign" class="mt-1 text-caption font-bold text-brand-red dark:text-brand-red-300">
            {{ t("dashboard.contracts.sign.waiting") }}
          </p>
        </template>
        <template #extra>
          <!-- An offered contract: what it asks, its period and until when it can be answered (Mockup 13 Board 1) -->
          <div v-if="entry.contract?.offer" class="grid grid-cols-[repeat(auto-fit,minmax(9rem,1fr))] gap-2">
            <div class="rounded-xl bg-brand-green px-3 py-2 text-white">
              <p class="text-label text-white/80">{{ t("dashboard.contracts.offer.amount") }}</p>
              <p class="font-extrabold">{{ formatMoney(entry.amount, entry.currency, locale) }}</p>
            </div>
            <div class="rounded-xl bg-site-hover px-3 py-2">
              <p class="text-label text-site-muted">{{ t("dashboard.contracts.offer.period") }}</p>
              <p class="font-extrabold text-site-heading">
                <template v-if="entry.start_date">{{ formatDate(entry.start_date, locale as LocaleCode) }}<template v-if="entry.end_date"> – {{ formatDate(entry.end_date, locale as LocaleCode) }}</template></template>
                <template v-else>—</template>
              </p>
            </div>
            <div v-if="entry.contract.offer.valid_till" class="rounded-xl bg-site-hover px-3 py-2">
              <p class="text-label text-site-muted">{{ t("dashboard.quotations.validTill") }}</p>
              <p class="font-extrabold text-site-heading">{{ formatDate(entry.contract.offer.valid_till, locale as LocaleCode) }}</p>
            </div>
          </div>
          <p v-else-if="entry.amount" class="font-extrabold text-site-heading">{{ formatMoney(entry.amount, entry.currency, locale) }}</p>
        </template>
        <template #badge>
          <span
            :class="[
              'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-caption font-bold',
              entry.contract ? statusBadge(entry.contract.status_color) : 'bg-site-hover text-site-heading',
            ]"
          >
            <LucideHourglass v-if="!entry.contract" class="size-3.5" aria-hidden="true" />
            {{ badgeLabel(entry) }}
          </span>
        </template>
        <template #actions>
          <!-- Pay it online or report a transfer, read it, and sign it once issued -->
          <template v-if="entry.contract">
            <button
              v-if="canPayOnline(entry.contract.payment)"
              type="button"
              :class="primaryButton"
              :disabled="paying === entry.contract.name"
              :aria-busy="paying === entry.contract.name"
              @click="pay(entry.contract.name)"
            >
              <LucideCreditCard class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.payment.payOnline") }}
            </button>
            <button
              v-if="entry.contract.payment && canReport(entry.contract.payment)"
              type="button"
              :class="outlineButton"
              :aria-expanded="reporting === entry.contract.name"
              @click="reporting = reporting === entry.contract.name ? null : entry.contract.name"
            >
              <LucideLandmark class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.payment.report") }}
            </button>
            <button
              v-if="entry.contract.can_sign"
              type="button"
              :class="canPayOnline(entry.contract.payment) ? outlineButton : primaryButton"
              @click="reading = entry.contract"
            >
              <LucidePenLine class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.sign.action") }}
            </button>
            <button v-else type="button" :class="outlineButton" @click="reading = entry.contract">
              <LucideFileText class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.document.view") }}
            </button>
          </template>
          <!-- An offered contract: its answer and the conversation with the team -->
          <button
            v-if="entry.contract?.offer"
            type="button"
            :class="entry.contract.offer.can_decide ? primaryButton : outlineButton"
            :aria-expanded="Boolean(open[keyOf(entry)])"
            @click="open[keyOf(entry)] = !open[keyOf(entry)]"
          >
            <LucideMessageSquare class="size-3.5" aria-hidden="true" />
            {{ t(entry.contract.offer.can_decide ? "dashboard.contracts.offer.decide" : "dashboard.contracts.offer.show") }}
          </button>
          <!-- What it asks to be paid, and the accepted quotation it follows -->
          <button
            v-if="entry.quotation || entry.contract?.payment"
            type="button"
            :class="outlineButton"
            :aria-expanded="Boolean(open[keyOf(entry)])"
            @click="open[keyOf(entry)] = !open[keyOf(entry)]"
          >
            <LucideReceipt class="size-3.5" aria-hidden="true" />
            {{ t(entry.quotation ? "dashboard.contracts.details" : "dashboard.contracts.paymentDetails") }}
          </button>
        </template>

        <ContractPayment v-if="entry.contract?.payment && isExpanded(entry)" :payment="entry.contract.payment" />
        <BaseNotice v-if="failed_payment && failed_payment === entry.contract?.name" kind="error" class="mt-4">
          {{ t("dashboard.contracts.payment.payFailed") }}
        </BaseNotice>
        <BaseNotice v-if="entry.contract?.payment_received" kind="success" class="mt-4">
          {{ t("dashboard.contracts.payment.receivedNotice") }}
        </BaseNotice>
        <TransferForm
          v-if="entry.contract?.payment && reporting === entry.contract.name"
          :name="entry.contract.name"
          :payment="entry.contract.payment"
          @reported="reported"
          @cancel="reporting = null"
        />
        <ContractOffer
          v-if="entry.contract?.offer && open[keyOf(entry)]"
          :name="entry.contract.name"
          :status="entry.contract.status"
          :offer="entry.contract.offer"
          :amount="entry.amount"
          :currency="entry.currency"
          @changed="changed(entry, $event)"
        />
        <QuotationPanel v-if="entry.quotation && open[keyOf(entry)]" :name="entry.quotation" />
      </RecordCard>
    </RecordList>

    <ContractDocument
      v-if="reading"
      :name="reading.name"
      :can-sign="reading.can_sign"
      @signed="signed"
      @close="reading = null"
    />
  </section>
</template>

<script lang="ts" setup>
import { computed, nextTick, onMounted, reactive, ref } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"
import LucideBadgeCheck from "~icons/lucide/badge-check"
import LucideCreditCard from "~icons/lucide/credit-card"
import LucideFileText from "~icons/lucide/file-text"
import LucideHandshake from "~icons/lucide/handshake"
import LucideHourglass from "~icons/lucide/hourglass"
import LucideLandmark from "~icons/lucide/landmark"
import LucideMessageSquare from "~icons/lucide/message-square"
import LucidePenLine from "~icons/lucide/pen-line"
import LucideReceipt from "~icons/lucide/receipt"

import BaseNotice from "@/components/base/BaseNotice.vue"
import ContractDocument from "@/components/dashboard/ContractDocument.vue"
import ContractOffer from "@/components/dashboard/ContractOffer.vue"
import ContractPayment from "@/components/dashboard/ContractPayment.vue"
import DashboardHeading from "@/components/dashboard/DashboardHeading.vue"
import NoMatches from "@/components/dashboard/NoMatches.vue"
import QuotationPanel from "@/components/dashboard/QuotationPanel.vue"
import RecordCard from "@/components/dashboard/RecordCard.vue"
import RecordFilters from "@/components/dashboard/RecordFilters.vue"
import RecordList from "@/components/dashboard/RecordList.vue"
import TransferForm from "@/components/dashboard/TransferForm.vue"
import { outlineButton, primaryButton } from "@/components/dashboard/rowButtons"
import {
	canPayOnline,
	payLanding,
	usePayOnline,
} from "@/composables/usePayOnline"
import { useRecordFilters } from "@/composables/useRecordFilters"
import { useRecordView } from "@/composables/useRecordView"
import { canReport } from "@/composables/useTransferReport"
import { dashboardPath, localePath } from "@/config/site"
import {
	type ContractEntry,
	type FilterOptions,
	getContracts,
	getFilterOptions,
} from "@/services/portal"
import type { LocaleCode } from "@/types"
import { formatDate, formatDateTime, formatMoney } from "@/utils/format"
import { statusKey } from "@/utils/quotation"
import { statusBadge } from "@/utils/status"

const { t, locale } = useI18n()
const { view, choose } = useRecordView("contracts")
const entries = ref<ContractEntry[] | null>(null)
const failed = ref(false)
/** The records whose details are open. */
const open = reactive<Record<string, boolean>>({})
// The contract open to read (and to sign), and the one just signed
type Contract = NonNullable<ContractEntry["contract"]>
const reading = ref<Contract | null>(null)
const justSigned = ref(false)
// The contract whose bank transfer is being reported
const reporting = ref<string | null>(null)
// The contract the overview's pay step, or an "Open contract", landed on, its card highlighted
const landed = ref<string | null>(null)
// Pay Online: the checkout being opened, or the contract whose checkout couldn't be
const { paying, failed: failed_payment, pay } = usePayOnline()
const route = useRoute()
const quotationsLink = computed(() =>
	localePath(`${dashboardPath}/quotations`, locale.value as LocaleCode),
)

function keyOf(entry: ContractEntry): string {
	return (entry.quotation ?? entry.contract?.name) as string
}

// Filtered by the contract's status; one not made yet is "Contract being prepared" (CON-Q138)
const options = ref<FilterOptions | null>(null)
const { filters, shown, keep, clear } = useRecordFilters(
	() => entries.value ?? [],
	(entry) => ({
		key: keyOf(entry),
		facility: entry.facility,
		status: entry.contract?.status ?? "preparing",
	}),
)
const statuses = computed(() => [
	...(options.value?.contract_statuses ?? []),
	{ value: "preparing", label: t("dashboard.contracts.preparing") },
])

/** An offered contract is labelled with the portal's quotation words (Mockup 13 Board 1), and one that can no longer
 *  be answered, past its Valid Till, is expired though naqel's daily job may not have marked it yet. */
function badgeLabel(entry: ContractEntry): string {
	const contract = entry.contract
	if (!contract) return t("dashboard.contracts.preparing")
	if (!contract.offer) return contract.status_label
	const awaiting = contract.status === "Open" || contract.status === "Revised"
	const status =
		awaiting && !contract.offer.can_decide ? "Expired" : contract.status
	return t(`dashboard.quotations.status.${statusKey(status)}`)
}

/** The card's ring: the contract an overview step landed on, else one awaiting the producer's answer. */
function highlightOf(entry: ContractEntry): string {
	if (landed.value && landed.value === entry.contract?.name)
		return "ring-2 ring-brand-leaf ring-offset-2 ring-offset-site-bg"
	return entry.contract?.offer?.can_decide ? "ring-2 ring-brand-red/60" : ""
}

/** Whether a record takes a row of its own: something is open or said below it. */
function isExpanded(entry: ContractEntry): boolean {
	const contract = entry.contract
	return Boolean(
		open[keyOf(entry)] ||
			(contract &&
				(reporting.value === contract.name ||
					failed_payment.value === contract.name ||
					contract.payment_received)),
	)
}

onMounted(async () => {
	try {
		;[entries.value, options.value] = await Promise.all([
			getContracts(),
			getFilterOptions(),
		])
	} catch {
		failed.value = true
		return
	}
	// An offer awaiting the producer's answer is open from the start, as a quotation is
	for (const entry of entries.value ?? [])
		if (entry.contract?.offer?.can_decide) open[keyOf(entry)] = true
	// The overview's next steps: the contract to sign opens at once; the one to pay lands on its payment panel
	// when Pay online is offered, else opens its transfer form (CON-Q117)
	// Matched on a contract only: an entry still being prepared has none, and its undefined name must not match an
	// absent query
	const entryNamed = (query: unknown) =>
		query
			? entries.value?.find((entry) => entry.contract?.name === query)
			: undefined
	const toSign = entryNamed(route.query.sign)?.contract
	reading.value = toSign?.can_sign ? toSign : null
	const toPay = entryNamed(route.query.pay)
	const landing = payLanding(toPay?.contract?.payment)
	if (toPay?.contract && landing === "form")
		reporting.value = toPay.contract.name
	// Its payment panel is shown open
	if (toPay && landing === "panel") open[keyOf(toPay)] = true
	// Opened from what became it: a request's or a quotation's "Open contract" (CON-P021 rules 2-3, task CON-S032)
	const toOpen =
		toPay && landing === "panel" ? toPay : entryNamed(route.query.open)
	if (toOpen?.contract) {
		landed.value = toOpen.contract.name
		await nextTick()
		document
			.getElementById(`contract-${toOpen.contract.name}`)
			?.scrollIntoView({ block: "center", behavior: "smooth" })
	}
})

/** Reported: the contracts as they now are, the transfer under review. */
function reported(contracts: ContractEntry[]) {
	entries.value = contracts
	reporting.value = null
}

/** Answered, or changed by the team: the contracts as they now are (none given: read again). The answered one stays
 *  listed, whatever the status filter. */
async function changed(
	entry: ContractEntry,
	contracts: ContractEntry[] | null,
) {
	keep(keyOf(entry))
	entries.value = contracts ?? (await getContracts())
}

/** Signed: the contracts as they now are (the menu's counts follow: services/http's CHANGED event). The signed
 *  one stays listed, whatever the status filter. */
function signed(contracts: ContractEntry[]) {
	const entry = entries.value?.find(
		(row) => row.contract?.name === reading.value?.name,
	)
	if (entry) keep(keyOf(entry))
	entries.value = contracts
	justSigned.value = true
}
</script>
