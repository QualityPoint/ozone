<template>
  <!-- A contract Ozone's team offers the producer (ozone/portal/contracts.py: _offer; Mockup 13): where it stands, the
       answer while it awaits one (OfferAnswer, as a quotation's), and the conversation with the team. The producer
       reads its comments but doesn't write there: its answers' messages are the ones it adds. -->
  <div class="mt-4 border-t-2 border-site-line pt-4">
    <!-- Where the contract stands (Mockup 13 Board 3); a rejected or expired one points to a new request -->
    <BaseNotice v-if="notice" :kind="noticeKind(notice)">
      <template v-if="notice === 'revised'">
        {{ t("dashboard.contracts.offer.notices.revised") }}
        <template v-if="offer.valid_till">{{ t("dashboard.contracts.offer.notices.answerBy") }} {{ date(offer.valid_till) }}{{ t("dashboard.contracts.offer.notices.fullStop") }}</template>
      </template>
      <template v-else-if="isFinal(notice)">
        {{ endedText }}
        <RouterLink :to="requestsLink" class="font-bold text-brand-green underline dark:text-brand-leaf">{{ t("dashboard.contracts.offer.notices.newRequest") }}</RouterLink>{{ t("dashboard.contracts.offer.notices.fullStop") }}
      </template>
      <template v-else>{{ t(`dashboard.contracts.offer.notices.${notice}`) }}</template>
      <span v-if="notice === 'rejected' && offer.reason" class="mt-2 block">
        <span class="font-bold text-site-heading">{{ t("dashboard.quotations.reason") }}</span>
        <q class="ms-2 whitespace-pre-line">{{ offer.reason }}</q>
      </span>
    </BaseNotice>

    <!-- The producer's answer (Board 2), shared with a quotation's -->
    <OfferAnswer
      v-if="offer.can_decide"
      prefix="dashboard.contracts.offer"
      :amount="money"
      :submit="answer"
    />

    <!-- The conversation with the team, read only -->
    <h3 class="mt-6 flex items-center gap-2 text-caption font-bold text-site-heading">
      <LucideMessageSquare class="size-4" aria-hidden="true" />
      {{ t("dashboard.quotations.conversation") }}
    </h3>
    <CommentThread :key="threadKey" :load="loadThread" />
  </div>
</template>

<script lang="ts" setup>
import { computed, ref } from "vue"
import { useI18n } from "vue-i18n"
import LucideMessageSquare from "~icons/lucide/message-square"

import BaseNotice from "@/components/base/BaseNotice.vue"
import CommentThread from "@/components/dashboard/CommentThread.vue"
import OfferAnswer from "@/components/dashboard/OfferAnswer.vue"
import { dashboardPath, localePath } from "@/config/site"
import {
	type ContractEntry,
	type ContractOffer,
	type QuotationDecision,
	type QuotationStatus,
	decideContract,
	getContractThread,
} from "@/services/portal"
import type { LocaleCode } from "@/types"
import { formatDate, formatMoney } from "@/utils/format"
import { isFinal, noticeKind, quotationNotice } from "@/utils/quotation"

const props = defineProps<{
	/** The contract's name, and its status as the list shows it. */
	name: string
	status: string
	offer: ContractOffer
	amount: number
	currency: string
}>()
const emit = defineEmits<{
	/** The producer answered, or the team changed the status: the contracts as they now are. */
	changed: [contracts: ContractEntry[] | null]
}>()

const { t, locale } = useI18n()
/** Reloads the conversation after an answer (its comment joins it). */
const threadKey = ref(0)

const notice = computed(() =>
	quotationNotice(props.status as QuotationStatus, props.offer.can_decide),
)
const money = computed(() =>
	formatMoney(props.amount, props.currency, locale.value),
)
const requestsLink = computed(() =>
	localePath(`${dashboardPath}/requests`, locale.value as LocaleCode),
)

function date(value: string): string {
	return formatDate(value, locale.value as LocaleCode)
}

/** A rejected or expired contract's notice, up to its link to a new request (one text, so the space before the link
 *  stays). */
const endedText = computed(() => {
	if (notice.value === "rejected")
		return t("dashboard.contracts.offer.notices.rejected")
	const until = props.offer.valid_till
	return [
		t("dashboard.contracts.offer.notices.expiredOn"),
		until ? date(until) : "",
		t("dashboard.contracts.offer.notices.expiredAfter"),
	]
		.filter(Boolean)
		.join(" ")
})

/** Sends the producer's answer: the list shows the contract's new status, and the conversation its message. */
async function answer(decision: QuotationDecision, message: string) {
	const contracts = await decideContract(props.name, decision, message)
	threadKey.value++
	emit("changed", contracts)
}

/** The conversation, read afresh (CommentThread refreshes it); a status the team changed elsewhere (a revised
 *  contract sent again) reloads the list too. */
async function loadThread() {
	const thread = await getContractThread(props.name)
	if (thread.status !== props.status) emit("changed", null)
	return thread
}
</script>
