<template>
  <!-- Contracts (ozone/portal/contracts.py): each quotation the producer accepted that Ozone's team has
       submitted, with the Service Contract that follows it ("being prepared" until the team issues it),
       and any other contract of the producer's Customer; a quotation's details open below it. Each contract
       opens as it prints (ContractDocument), and an issued one waiting for the producer's signature is
       signed there. One Awaiting Payment shows what it asks (ContractPayment), is paid online through
       Moyasar's checkout when offered (usePayOnline; CON-S027) and takes the report of a bank transfer
       (TransferForm; CON-S019, Mockup 11). `?sign=<contract>` opens it to sign, and `?pay=<contract>`
       lands on its payment panel when Pay online is offered, else opens its transfer form (the
       overview's next steps, CON-Q117). -->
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

    <ul v-else class="mt-8 space-y-3">
      <li
        v-for="entry in entries"
        :id="entry.contract ? `contract-${entry.contract.name}` : undefined"
        :key="entry.quotation ?? entry.contract?.name"
        class="dash-rise"
      >
        <BaseCard
          :class="[
            'p-5 transition',
            landed && landed === entry.contract?.name && 'ring-2 ring-brand-leaf ring-offset-2 ring-offset-site-bg',
          ]"
        >
          <div class="flex flex-wrap items-start justify-between gap-4">
            <div class="flex min-w-0 gap-4">
              <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-site-hover text-brand-green dark:text-brand-leaf">
                <LucideHandshake class="size-5" aria-hidden="true" />
              </span>
              <div class="min-w-0">
                <p class="font-extrabold text-site-heading">{{ entry.service_title || entry.contract?.name }}</p>
                <p class="mt-0.5 text-caption text-site-muted">
                  <template v-if="entry.facility_title">{{ entry.facility_title }} · </template>
                  <span dir="ltr">{{ entry.contract?.name ?? entry.quotation }}</span>
                </p>
                <p v-if="entry.start_date" class="mt-1 text-caption text-site-muted">
                  {{ formatDate(entry.start_date, locale as LocaleCode) }}<template v-if="entry.end_date"> – {{ formatDate(entry.end_date, locale as LocaleCode) }}</template>
                </p>
              </div>
            </div>
            <div class="text-end">
              <span
                :class="[
                  'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-caption font-bold',
                  entry.contract ? statusBadge(entry.contract.status_color) : 'bg-site-hover text-site-heading',
                ]"
              >
                <LucideHourglass v-if="!entry.contract" class="size-3.5" aria-hidden="true" />
                {{ entry.contract?.status_label ?? t("dashboard.contracts.preparing") }}
              </span>
              <p v-if="entry.amount" class="mt-2 font-extrabold text-site-heading">{{ formatMoney(entry.amount, entry.currency, locale) }}</p>
            </div>
          </div>

          <!-- What it asks to be paid before it takes effect -->
          <ContractPayment v-if="entry.contract?.payment" :payment="entry.contract.payment" />

          <!-- The contract itself: pay it online or report a transfer, read it, and sign it once issued -->
          <div v-if="entry.contract" class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2">
            <BaseButton
              v-if="canPayOnline(entry.contract.payment)"
              :disabled="paying === entry.contract.name"
              :aria-busy="paying === entry.contract.name"
              @click="pay(entry.contract.name)"
            >
              <LucideCreditCard class="size-4" aria-hidden="true" />
              {{ t("dashboard.contracts.payment.payOnline") }}
            </BaseButton>
            <BaseButton
              v-if="entry.contract.payment && canReport(entry.contract.payment)"
              variant="outline"
              :aria-expanded="reporting === entry.contract.name"
              @click="reporting = reporting === entry.contract.name ? null : entry.contract.name"
            >
              <LucideLandmark class="size-4" aria-hidden="true" />
              {{ t("dashboard.contracts.payment.report") }}
            </BaseButton>
            <BaseButton
              v-if="entry.contract.can_sign"
              :variant="canPayOnline(entry.contract.payment) ? 'outline' : 'primary'"
              @click="reading = entry.contract"
            >
              <LucidePenLine class="size-4" aria-hidden="true" />
              {{ t("dashboard.contracts.sign.action") }}
            </BaseButton>
            <button
              v-else
              type="button"
              class="inline-flex items-center gap-1.5 rounded-full border-2 border-site-heading px-4 py-1.5 text-label font-bold text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-leaf"
              @click="reading = entry.contract"
            >
              <LucideFileText class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.document.view") }}
            </button>
            <span v-if="entry.contract.can_sign" class="text-caption font-bold text-brand-red dark:text-brand-red-300">
              {{ t("dashboard.contracts.sign.waiting") }}
            </span>
            <span v-if="entry.contract.signed" class="inline-flex items-center gap-1.5 text-caption font-bold text-brand-green dark:text-brand-leaf">
              <LucideBadgeCheck class="size-4" aria-hidden="true" />
              {{ t("dashboard.contracts.sign.signedBy") }} {{ entry.contract.signed.signee }}
              <template v-if="entry.contract.signed.signed_on">· <span dir="ltr">{{ formatDateTime(entry.contract.signed.signed_on, locale as LocaleCode) }}</span></template>
            </span>
          </div>
          <BaseNotice v-if="failed_payment === entry.contract?.name" kind="error" class="mt-4">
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

          <!-- The accepted quotation it follows -->
          <template v-if="entry.quotation">
            <button
              type="button"
              class="mt-4 inline-flex items-center gap-1.5 rounded-full border-2 border-site-line px-4 py-1.5 text-label font-bold text-site-heading transition hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-leaf"
              :aria-expanded="Boolean(open[entry.quotation])"
              @click="open[entry.quotation] = !open[entry.quotation]"
            >
              <LucideReceipt class="size-3.5" aria-hidden="true" />
              {{ t("dashboard.contracts.details") }}
              <span dir="ltr">{{ entry.quotation }}</span>
            </button>
            <QuotationPanel v-if="open[entry.quotation]" :name="entry.quotation" />
          </template>
        </BaseCard>
      </li>
    </ul>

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
import LucidePenLine from "~icons/lucide/pen-line"
import LucideReceipt from "~icons/lucide/receipt"

import BaseButton from "@/components/base/BaseButton.vue"
import BaseCard from "@/components/base/BaseCard.vue"
import BaseNotice from "@/components/base/BaseNotice.vue"
import ContractDocument from "@/components/dashboard/ContractDocument.vue"
import ContractPayment from "@/components/dashboard/ContractPayment.vue"
import DashboardHeading from "@/components/dashboard/DashboardHeading.vue"
import QuotationPanel from "@/components/dashboard/QuotationPanel.vue"
import TransferForm from "@/components/dashboard/TransferForm.vue"
import {
	canPayOnline,
	payLanding,
	usePayOnline,
} from "@/composables/usePayOnline"
import { canReport } from "@/composables/useTransferReport"
import { dashboardPath, localePath } from "@/config/site"
import { type ContractEntry, getContracts } from "@/services/portal"
import type { LocaleCode } from "@/types"
import { formatDate, formatDateTime, formatMoney } from "@/utils/format"
import { statusBadge } from "@/utils/status"

const { t, locale } = useI18n()
const entries = ref<ContractEntry[] | null>(null)
const failed = ref(false)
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

onMounted(async () => {
	try {
		entries.value = await getContracts()
	} catch {
		failed.value = true
		return
	}
	// The overview's next steps: the contract to sign opens at once; the one to pay lands on its payment panel
	// when Pay online is offered, else opens its transfer form (CON-Q117)
	// Matched on a contract only: an entry still being prepared has none, and its undefined name must not match an
	// absent query
	const contractNamed = (query: unknown) =>
		query
			? entries.value?.find((entry) => entry.contract?.name === query)?.contract
			: undefined
	const toSign = contractNamed(route.query.sign)
	reading.value = toSign?.can_sign ? toSign : null
	const toPay = contractNamed(route.query.pay)
	const landing = payLanding(toPay?.payment)
	if (toPay && landing === "form") reporting.value = toPay.name
	// Opened from what became it: a request's or a quotation's "Open contract" (CON-P021 rules 2-3, task CON-S032)
	const toOpen =
		toPay && landing === "panel" ? toPay : contractNamed(route.query.open)
	if (toOpen) {
		landed.value = toOpen.name
		await nextTick()
		document
			.getElementById(`contract-${toOpen.name}`)
			?.scrollIntoView({ block: "center", behavior: "smooth" })
	}
})

/** Reported: the contracts as they now are, the transfer under review. */
function reported(contracts: ContractEntry[]) {
	entries.value = contracts
	reporting.value = null
}

/** Signed: the contracts as they now are (the menu's counts follow: services/http's CHANGED event). */
function signed(contracts: ContractEntry[]) {
	entries.value = contracts
	justSigned.value = true
}
</script>
