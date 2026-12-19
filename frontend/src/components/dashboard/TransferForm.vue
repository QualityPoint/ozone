<template>
  <!-- Report a bank transfer for a contract Awaiting Payment (CON-S019, Mockup 11 Board 2): where to send it (the
       company's bank account, the contract's number as the reference), then the transfer's number, date and
       amount, prefilled with what is still to pay, and its receipt, all required. naqel records it as a draft
       Payment Entry for Ozone's team to check (naqel/utils/contract/transfer.py: report_transfer). -->
  <form class="mt-4 space-y-5 rounded-2xl border-2 border-site-line p-4 sm:p-5" novalidate @submit.prevent="submit">
    <div v-if="payment.bank">
      <p class="font-extrabold text-site-heading">① {{ t("dashboard.contracts.payment.sendTo") }}</p>
      <dl class="mt-3 grid gap-3 rounded-xl bg-site-tint p-4 text-caption sm:grid-cols-2">
        <div v-for="row in bankRows" :key="row.key">
          <dt class="text-site-muted">{{ t(`dashboard.contracts.payment.bank.${row.key}`) }}</dt>
          <dd class="mt-0.5 font-bold text-site-heading" :dir="row.ltr ? 'ltr' : undefined">{{ row.value }}</dd>
        </div>
      </dl>
      <p class="mt-2 text-caption text-site-muted">
        {{ t("dashboard.contracts.payment.transferWhat") }}
        <span class="font-bold text-site-heading">{{ formatMoney(payment.to_pay, payment.currency, locale) }}</span>{{ t("dashboard.contracts.payment.thenTell") }}
      </p>
    </div>

    <fieldset class="space-y-4">
      <legend class="font-extrabold text-site-heading">② {{ t("dashboard.contracts.payment.tellUs") }}</legend>
      <div class="grid gap-4 sm:grid-cols-2">
        <BaseInput v-model="form.number" :label="t('dashboard.contracts.payment.number')" :error="errors.number" dir="ltr" required />
        <BaseInput v-model="form.date" type="date" :label="t('dashboard.contracts.payment.date')" :error="errors.date" required />
        <BaseInput v-model="form.amount" type="number" min="0" step="0.01" :label="`${t('dashboard.contracts.payment.amount')} (${payment.currency})`" :error="errors.amount" dir="ltr" required />
        <FileField v-model="form.file_url" :label="t('dashboard.contracts.payment.receipt')" :error="errors.file_url" />
      </div>
      <p class="text-caption text-site-muted">{{ t("dashboard.contracts.payment.checkHint") }}</p>
    </fieldset>

    <BaseNotice v-if="notice" :kind="notice.kind">{{ notice.text }}</BaseNotice>
    <div class="flex flex-wrap gap-3">
      <BaseButton type="submit" :loading="busy">
        {{ t("dashboard.contracts.payment.send") }}
      </BaseButton>
      <BaseButton variant="outline" :disabled="busy" @click="emit('cancel')">
        {{ t("dashboard.contracts.payment.cancel") }}
      </BaseButton>
    </div>
  </form>
</template>

<script lang="ts" setup>
import { computed } from "vue"
import { useI18n } from "vue-i18n"

import BaseButton from "@/components/base/BaseButton.vue"
import BaseInput from "@/components/base/BaseInput.vue"
import BaseNotice from "@/components/base/BaseNotice.vue"
import FileField from "@/components/dashboard/FileField.vue"
import { useTransferReport } from "@/composables/useTransferReport"
import type { ContractEntry, ContractPayment } from "@/services/portal"
import { formatIban, formatMoney } from "@/utils/format"

const props = defineProps<{ name: string; payment: ContractPayment }>()
const emit = defineEmits<{
	reported: [contracts: ContractEntry[]]
	cancel: []
}>()

const { t, locale } = useI18n()
const { form, errors, busy, notice, submit } = useTransferReport(
	props.name,
	props.payment,
	(contracts) => emit("reported", contracts),
)

const bankRows = computed(() => {
	const bank = props.payment.bank
	if (!bank) return []
	return [
		{ key: "bank", value: bank.bank, ltr: false },
		{ key: "accountName", value: bank.account_name, ltr: false },
		{ key: "iban", value: formatIban(bank.iban), ltr: true },
		{ key: "reference", value: bank.reference, ltr: true },
	]
})
</script>
