<template>
  <!-- The producer's answer to an offer Ozone's team sent (a quotation, Mockup 07 Board 2; a contract, Mockup 13 Board
       2): chosen first; asking for a revision and rejecting each open their own box, whose message naqel requires (its
       refusal shows under the box). The words are the offer's own (`prefix`: dashboard.quotations or
       dashboard.contracts.offer); what an answer does is the offer's (`submit`). -->
  <div class="mt-4 rounded-2xl border-2 border-brand-green/40 p-5 dark:border-brand-leaf/40">
    <template v-if="!choosing">
      <p class="font-extrabold text-site-heading">{{ t(`${prefix}.decide`) }}</p>
      <p class="mt-1 text-caption text-site-muted">{{ t(`${prefix}.decideHint`) }}</p>
      <div class="mt-4 flex flex-wrap gap-3">
        <BaseButton @click="choose('Accepted')">
          <LucideCheck class="size-4" aria-hidden="true" />
          {{ t(`${prefix}.accept`) }}
        </BaseButton>
        <BaseButton variant="outline" @click="choose('Revision Requested')">
          <LucidePencil class="size-4" aria-hidden="true" />
          {{ t(`${prefix}.revise`) }}
        </BaseButton>
        <BaseButton variant="outline" @click="choose('Rejected')">
          <LucideX class="size-4" aria-hidden="true" />
          {{ t(`${prefix}.reject`) }}
        </BaseButton>
      </div>
    </template>
    <!-- Accept: confirmed with the amount -->
    <div v-else-if="choosing === 'Accepted'" class="flex flex-wrap items-center gap-3">
      <span class="text-caption text-site-text">
        {{ t(`${prefix}.acceptConfirm`) }} {{ amount }}{{ t(`${prefix}.questionMark`) }}
        <template v-if="te(`${prefix}.acceptNext`)">{{ t(`${prefix}.acceptNext`) }}</template>
      </span>
      <BaseButton :loading="busy" @click="decide('Accepted')">{{ t(`${prefix}.accept`) }}</BaseButton>
      <BaseButton variant="outline" :disabled="busy" @click="choose(null)">{{ t("dashboard.cancel") }}</BaseButton>
      <p v-if="decisionError" class="basis-full text-caption font-bold text-brand-red dark:text-brand-red-300">{{ decisionError }}</p>
    </div>
    <!-- Ask for a revision, or reject: the message -->
    <template v-else>
      <p class="font-extrabold text-site-heading">
        {{ choosing === "Rejected" ? t(`${prefix}.rejectTitle`) : t(`${prefix}.revise`) }}
      </p>
      <label :for="commentId" class="mb-1.5 mt-3 block text-caption font-bold text-site-heading">
        {{ choosing === "Rejected" ? t(`${prefix}.rejectLabel`) : t(`${prefix}.reviseLabel`) }}
      </label>
      <textarea
        :id="commentId"
        v-model="comment"
        rows="3"
        maxlength="4000"
        :aria-describedby="hintId"
        :aria-invalid="decisionError ? 'true' : undefined"
        :class="[
          'block w-full rounded-2xl border-2 bg-site-bg px-4 py-3 text-body text-site-text transition',
          'focus:border-brand-green focus:outline-none focus:ring-4 focus:ring-brand-leaf/25 dark:focus:border-brand-leaf',
          decisionError ? 'border-brand-red' : 'border-site-line',
        ]"
      />
      <p v-if="decisionError" class="mt-1.5 text-caption font-bold text-brand-red dark:text-brand-red-300">{{ decisionError }}</p>
      <p :id="hintId" class="mt-1.5 text-caption text-site-muted">
        {{ choosing === "Rejected" ? t(`${prefix}.rejectHint`) : t(`${prefix}.reviseHint`) }}
      </p>
      <div class="mt-4 flex flex-wrap gap-3">
        <BaseButton :variant="choosing === 'Rejected' ? 'accent' : 'primary'" :loading="busy" @click="decide(choosing)">
          {{ choosing === "Rejected" ? t(`${prefix}.reject`) : t(`${prefix}.reviseSend`) }}
        </BaseButton>
        <BaseButton variant="outline" :disabled="busy" @click="choose(null)">{{ t("dashboard.cancel") }}</BaseButton>
      </div>
    </template>
  </div>
</template>

<script lang="ts" setup>
import { onMounted, ref, useId, watch } from "vue"
import { useI18n } from "vue-i18n"
import LucideCheck from "~icons/lucide/check"
import LucidePencil from "~icons/lucide/pencil"
import LucideX from "~icons/lucide/x"

import BaseButton from "@/components/base/BaseButton.vue"
import { refusal } from "@/composables/useFormSubmit"
import type { QuotationDecision } from "@/services/portal"
import { needsMessage } from "@/utils/quotation"

const props = defineProps<{
	/** The messages' prefix: the offer's own words (dashboard.quotations, dashboard.contracts.offer). */
	prefix: string
	/** What accepting commits to, formatted, for the confirmation. */
	amount: string
	/** Sends the answer; its refusal (naqel's words) shows under the box, which stays open. */
	submit: (decision: QuotationDecision, comment: string) => Promise<void>
	/** The answer a row's button asked for, chosen as the panel opens (Mockup 14 Board 4); a new object each time. */
	start?: { decision: QuotationDecision }
}>()

const { t, te } = useI18n()
const commentId = useId()
const hintId = useId()
const comment = ref("")
/** The answer being given: Accept's confirmation, or the box of a revision request or a rejection. */
const choosing = ref<QuotationDecision | null>(null)
const decisionError = ref("")
const busy = ref(false)

watch(
	() => props.start,
	(start) => start && choose(start.decision),
)

onMounted(() => {
	if (props.start) choosing.value = props.start.decision
})

/** Opens an answer (its confirmation or its box), or goes back to the three. */
function choose(decision: QuotationDecision | null) {
	choosing.value = decision
	comment.value = ""
	decisionError.value = ""
}

/** Sends the answer. A missing message is naqel's to refuse: its words show under the box, which stays open. */
async function decide(decision: QuotationDecision) {
	busy.value = true
	try {
		await props.submit(
			decision,
			needsMessage(decision) ? comment.value.trim() : "",
		)
		choose(null)
	} catch (error) {
		decisionError.value = refusal(error, t)
	} finally {
		busy.value = false
	}
}
</script>
