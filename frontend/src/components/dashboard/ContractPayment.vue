<template>
  <!-- What a contract Awaiting Payment asks before it takes effect (ozone/portal/contracts.py: _payment; CON-S019,
       Mockup 11 Boards 1 and 3): Required, Received and To pay; or the bank transfer under review; or the last one
       refused with Ozone's reason. Reporting a transfer is TransferForm, opened from the Contracts page. -->
  <div class="mt-4">
    <BaseNotice v-if="payment.under_review" kind="warning">
      {{ t("dashboard.contracts.payment.underReview") }}
      <span class="mt-1 block font-bold">{{ details(payment.under_review) }}</span>
    </BaseNotice>

    <BaseNotice v-else-if="payment.refused">
      {{ t("dashboard.contracts.payment.refused") }}
      <span class="mt-1 block font-bold">{{ details(payment.refused) }}</span>
      <span class="mt-2 block">
        <span class="font-bold text-site-heading">{{ t("dashboard.contracts.payment.reason") }}:</span>
        {{ payment.refused.reason }}
      </span>
    </BaseNotice>

    <div v-else class="rounded-2xl border-2 border-site-line p-4">
      <p class="font-extrabold text-site-heading">{{ t("dashboard.contracts.payment.title") }}</p>
      <dl class="mt-3 grid gap-3 text-caption sm:grid-cols-3">
        <div v-for="figure in figures" :key="figure.key" class="rounded-xl bg-site-tint px-3 py-2">
          <dt class="text-site-muted">{{ t(`dashboard.contracts.payment.${figure.key}`) }}</dt>
          <dd :class="['mt-0.5 font-extrabold', figure.key === 'toPay' ? 'text-brand-red dark:text-brand-red-300' : 'text-site-heading']">
            {{ money(figure.value) }}
          </dd>
        </div>
      </dl>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { computed } from "vue"
import { useI18n } from "vue-i18n"

import BaseNotice from "@/components/base/BaseNotice.vue"
import type { ContractPayment, ReportedTransfer } from "@/services/portal"
import type { LocaleCode } from "@/types"
import { formatDate, formatMoney } from "@/utils/format"

const props = defineProps<{ payment: ContractPayment }>()
const { t, locale } = useI18n()

const figures = computed(() => [
	{ key: "required", value: props.payment.required },
	{ key: "received", value: props.payment.received },
	{ key: "toPay", value: props.payment.to_pay },
])

function money(value: number, currency = props.payment.currency): string {
	return formatMoney(value, currency, locale.value)
}

/** "Transfer No. 778123 · Dec 14, 2026 · SAR 3,680.00": the numbers keep their order in Arabic. */
function details(transfer: ReportedTransfer): string {
	return [
		transfer.number &&
			`${t("dashboard.contracts.payment.transferNo")} ${transfer.number}`,
		transfer.date && formatDate(transfer.date, locale.value as LocaleCode),
		transfer.amount != null &&
			money(transfer.amount, transfer.currency ?? props.payment.currency),
	]
		.filter(Boolean)
		.join(" · ")
}
</script>
