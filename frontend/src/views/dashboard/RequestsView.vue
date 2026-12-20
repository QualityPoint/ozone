<template>
	<!-- Service requests (ozone/portal/requests.py): the producer's requests, and the form to ask for
       a service at one of its facilities. A request is Open once sent, Ozone's sales team's to review, who
       may ask for clarification in its comments (CommentThread) before the quotation (CON-P014, Mockup 16; task
       CON-S037). Each card offers what the producer may do in its status (Mockups 03, 16): change it while Open,
       Require Clarification or Clarified (its facility and service locked as first sent, the conversation above the
       form in Require Clarification), withdraw it with a reason
       before any quotation follows; a Withdrawn or Rejected one shows its reason (naqel's Status Reason). An ending
       that came through a quotation is on the Quotations page alone. The form asks only what the producer knows: the size in the Service Setup's unit, the
       wastes of each waste type (its defaults start it, and stay unless the service allows removing them;
       others may be added), when it starts and for how long, and the license it holds when
       the service grants one. -->
	<section>
		<DashboardHeading
			:eyebrow="t('dashboard.nav.groups.operations')"
			:title="t('dashboard.nav.requests')"
			:intro="t('dashboard.requests.intro')"
		>
			<BaseButton v-if="!editing && options?.facilities.length" @click="open()">
				<LucidePlus class="size-4" aria-hidden="true" />
				{{ t("dashboard.requests.add") }}
			</BaseButton>
		</DashboardHeading>
		<BaseNotice v-if="failed" class="mt-8">{{ t("dashboard.loadFailed") }}</BaseNotice>
		<BaseNotice v-if="sent" kind="success" class="mt-8">{{ t(sent) }}</BaseNotice>
		<p v-if="options && !options.facilities.length" class="mt-8 text-site-muted">
			{{ t("dashboard.requests.noFacilities") }}
			<RouterLink
				:to="facilitiesLink"
				class="font-bold text-brand-green underline dark:text-brand-leaf"
				>{{ t("dashboard.nav.facilities") }}</RouterLink
			>
		</p>

		<BaseCard
			v-if="editing && options"
			as="form"
			class="mt-8 p-6"
			novalidate
			@submit.prevent="send('save')"
		>
			<h2 class="text-title font-extrabold text-site-heading">
				{{
					editingName
						? t("dashboard.requests.editTitle")
						: t("dashboard.requests.addTitle")
				}}
				<span
					v-if="editingName"
					class="text-caption font-bold text-site-muted"
					dir="ltr"
					>{{ editingName }}</span
				>
			</h2>
			<!-- In Require Clarification: the conversation with Ozone's team above the form, the team's question in it
           (CON-Q090) -->
			<template v-if="inClarification && editingName">
				<h3 class="mt-5 flex items-center gap-2 text-caption font-bold text-site-heading">
					<LucideMessageSquare class="size-4" aria-hidden="true" />
					{{ t("dashboard.requests.conversation") }}
				</h3>
				<CommentThread :key="editingName" :load="loadEditing" />
			</template>
			<BaseNotice v-if="form.notice.value" :kind="form.notice.value.kind" class="mt-4">{{
				form.notice.value.text
			}}</BaseNotice>
			<BaseNotice v-if="formFailed" class="mt-4">{{ formFailed }}</BaseNotice>
			<!-- A request being changed keeps its facility and service as first sent (CON-P014 rule 6, Mockup 16 Board 3) -->
			<div class="mt-5 grid gap-5 md:grid-cols-2">
				<BaseSelect
					v-model="draft.facility"
					:label="t('dashboard.requests.facility')"
					:options="options.facilities"
					:placeholder="t('dashboard.requests.facilityPick')"
					:error="form.errors.value.facility"
					:disabled="Boolean(editingName)"
					:class="editingName ? 'opacity-60' : ''"
				/>
				<BaseSelect
					v-model="draft.service_type"
					:label="t('dashboard.requests.service')"
					:options="options.service_types"
					:placeholder="t('dashboard.requests.servicePick')"
					:error="form.errors.value.service_type"
					:disabled="Boolean(editingName)"
					:class="editingName ? 'opacity-60' : ''"
				/>
				<p v-if="editingName" class="text-caption text-site-muted md:col-span-2">
					{{ t("dashboard.requests.keptAsSent") }}
				</p>

				<template v-if="spec">
					<BaseSelect
						v-model="draft.facility_uom"
						:label="t('dashboard.requests.measure')"
						:options="spec.uoms"
					/>
					<template v-if="unit && !unit.composite">
						<BaseInput
							v-model="draft.facility_measurement"
							:label="t('dashboard.requests.measurement')"
							type="number"
							inputmode="decimal"
							min="0"
							:step="unit.whole_number ? 1 : 'any'"
							dir="ltr"
							:error="form.errors.value.facility_measurement"
						/>
					</template>
					<template v-else-if="unit">
						<BaseInput
							v-for="part in unit.parts"
							:key="part.value"
							v-model="parts[part.value]"
							:label="part.label"
							type="number"
							inputmode="decimal"
							min="0"
							:step="part.whole_number ? 1 : 'any'"
							dir="ltr"
							:error="form.errors.value[`part:${part.value}`]"
						/>
					</template>
					<!-- The dates: the start, and the end when the service has one (from its minimum period at the
               earliest); the duration and its unit follow from them (utils/duration, as naqel sets them) -->
					<BaseInput
						v-model="draft.start_date"
						:label="t('dashboard.requests.startDate')"
						type="date"
						:error="form.errors.value.start_date"
					/>
					<template v-if="spec.has_end_date">
						<BaseInput
							v-model="draft.end_date"
							:label="t('dashboard.requests.endDate')"
							type="date"
							:min="minimumEnd || draft.start_date || undefined"
							:error="form.errors.value.end_date"
						/>
						<div
							class="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-3 md:col-start-2"
						>
							<BaseInput
								:model-value="duration ? String(duration.count) : ''"
								:label="t('dashboard.requests.duration')"
								dir="ltr"
								readonly
							/>
							<BaseInput
								:model-value="durationUnit"
								:label="t('dashboard.requests.durationUom')"
								readonly
							/>
						</div>
					</template>
					<template v-if="spec.grants_license">
						<BaseSelect
							v-model="draft.license_status"
							:label="t('dashboard.requests.licenseStatus')"
							:options="spec.license_statuses"
							:placeholder="t('dashboard.establishment.pick')"
							:error="form.errors.value.license_status"
						/>
						<template v-if="draft.license_status === 'Renewal'">
							<BaseInput
								v-model="draft.license_no"
								:label="t('dashboard.requests.licenseNo')"
								dir="ltr"
								:error="form.errors.value.license_no"
							/>
							<FileField
								v-model="draft.license_document"
								:label="t('dashboard.requests.licenseDocument')"
							/>
						</template>
					</template>
				</template>
			</div>

			<!-- The document the service requires (one of its Registration Documents): kept with the facility, so a
           facility that already holds one shows it, and isn't asked again -->
			<fieldset v-if="spec?.documents.required.length" class="mt-8">
				<legend class="text-caption font-bold text-site-heading">
					{{ t("dashboard.requests.document") }}
				</legend>
				<p class="mt-1 text-caption text-site-muted">
					{{ t("dashboard.requests.documentHint") }}
				</p>
				<div
					v-if="spec.documents.on_file"
					class="mt-3 flex flex-wrap items-center gap-3 rounded-2xl border-2 border-brand-leaf/60 bg-brand-leaf/10 px-4 py-3"
				>
					<LucideFileCheck
						class="size-5 text-brand-green dark:text-brand-leaf"
						aria-hidden="true"
					/>
					<span class="font-bold text-site-heading">{{
						spec.documents.on_file.label
					}}</span>
					<span class="text-site-text" dir="ltr">{{
						spec.documents.on_file.document_number
					}}</span>
					<span
						class="ms-auto text-caption font-bold text-brand-green dark:text-brand-leaf"
						>{{ t("dashboard.requests.documentOnFile") }}</span
					>
				</div>
				<div v-else class="mt-4 grid gap-5 md:grid-cols-2">
					<BaseSelect
						v-model="doc.key"
						:label="t('dashboard.facilities.documentType')"
						:options="documentOptions"
						:placeholder="t('dashboard.facilities.documentPick')"
						:error="form.errors.value['document:type']"
					/>
					<BaseInput
						v-model="doc.document_number"
						:label="t('dashboard.facilities.documentNumber')"
						dir="ltr"
						:error="form.errors.value['document:number']"
					/>
					<BaseInput
						v-model="doc.issue_date"
						:label="t('dashboard.facilities.issueDate')"
						type="date"
					/>
					<BaseInput
						v-if="documentType?.has_expiry_date"
						v-model="doc.expiry_date"
						:label="t('dashboard.facilities.expiryDate')"
						type="date"
					/>
					<FileField
						v-model="doc.credential"
						:label="t('dashboard.facilities.file')"
						:error="form.errors.value['document:file']"
						class="md:col-span-2"
					/>
				</div>
			</fieldset>

			<!-- The wastes of each waste type: its defaults to start with (locked when the service keeps them), and
           the others the producer adds -->
			<fieldset v-if="spec?.waste_types.length" class="mt-8">
				<legend class="text-caption font-bold text-site-heading">
					{{ t("dashboard.requests.wastes") }}
				</legend>
				<p class="mt-1 text-caption text-site-muted">
					{{
						spec.defaults_locked
							? t("dashboard.requests.wastesHint")
							: t("dashboard.requests.wastesHintOpen")
					}}
				</p>
				<div class="mt-4 grid gap-4 lg:grid-cols-3">
					<div
						v-for="type in spec.waste_types"
						:key="type.waste_type"
						class="rounded-2xl border-2 border-site-line p-4"
					>
						<p
							class="flex items-baseline justify-between gap-3 font-extrabold text-site-heading"
						>
							{{ type.label }}
							<span class="text-caption font-bold text-site-muted" dir="ltr"
								>{{ type.percentage }}%</span
							>
						</p>
						<ul class="mt-3 flex flex-wrap gap-2">
							<template v-for="name in chosen[type.waste_type]" :key="name">
								<li
									v-if="isLocked(type, name)"
									class="inline-flex items-center gap-1.5 rounded-full bg-brand-green px-3 py-1 text-label font-bold text-white"
									:title="t('dashboard.requests.defaultWaste')"
								>
									<LucideLock class="size-3" aria-hidden="true" />
									{{ wasteLabel(type, name) }}
								</li>
								<li
									v-else
									class="inline-flex items-center gap-1 rounded-full border-2 border-brand-green px-3 py-0.5 text-label font-bold text-site-heading dark:border-brand-leaf"
								>
									{{ wasteLabel(type, name) }}
									<button
										type="button"
										class="grid size-5 place-items-center rounded-full hover:bg-site-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-leaf"
										:aria-label="`${t('dashboard.cancel')} ${wasteLabel(
											type,
											name
										)}`"
										@click="removeWaste(type.waste_type, name)"
									>
										<LucideX class="size-3.5" aria-hidden="true" />
									</button>
								</li>
							</template>
						</ul>
						<p
							v-if="form.errors.value[`wastes:${type.waste_type}`]"
							class="mt-2 text-caption font-bold text-brand-red dark:text-brand-red-300"
						>
							{{ form.errors.value[`wastes:${type.waste_type}`] }}
						</p>
						<BaseSelect
							v-if="addable(type).length"
							:model-value="''"
							:label="t('dashboard.requests.addWaste')"
							:options="addable(type)"
							:placeholder="t('dashboard.requests.wastePick')"
							class="mt-4"
							@update:model-value="addWaste(type.waste_type, $event)"
						/>
					</div>
				</div>
			</fieldset>

			<!-- A new request is sent once saved, Open (Mockup 16 Board 1); one being changed keeps its status (Board 3). In
           Require Clarification: saved and sent as the clarification (Clarified), or saved and left waiting for it
           (Mockup 03 Board 3) -->
			<p v-if="!editingName" class="mt-8 text-caption text-site-muted">
				{{ t("dashboard.requests.submitHint") }}
			</p>
			<div :class="['flex flex-wrap gap-3', editingName ? 'mt-8' : 'mt-3']">
				<BaseButton
					v-if="inClarification"
					:loading="form.busy.value && action === 'clarify'"
					:disabled="!spec || form.busy.value"
					@click="send('clarify')"
					>{{ t("dashboard.requests.saveAndClarify") }}</BaseButton
				>
				<BaseButton
					type="submit"
					:variant="inClarification ? 'outline' : 'primary'"
					:loading="form.busy.value && action === 'save'"
					:disabled="!spec || form.busy.value"
				>
					<template v-if="editingName">{{ t("dashboard.requests.saveChanges") }}</template>
					<template v-else>
						<LucideSend class="size-4 rtl:-scale-x-100" aria-hidden="true" />
						{{ t("dashboard.requests.submit") }}
					</template>
				</BaseButton>
				<BaseButton variant="outline" @click="editing = false">{{
					t("dashboard.cancel")
				}}</BaseButton>
			</div>
		</BaseCard>

		<!-- The filters, with the grid or list switch at their end (Mockup 14 Board 1) -->
		<div
			v-if="requests && options && (requests.length || filtered || listFiltered)"
			class="mt-8 flex flex-wrap items-end gap-3"
		>
			<BaseSelect
				v-model="filters.facility"
				:label="t('dashboard.requests.facility')"
				:options="withAll(options.facilities, t('dashboard.requests.all'))"
				class="min-w-44 flex-1"
			/>
			<BaseSelect
				v-model="filters.service_type"
				:label="t('dashboard.requests.service')"
				:options="withAll(options.service_types, t('dashboard.requests.all'))"
				class="min-w-44 flex-1"
			/>
			<BaseSelect
				v-model="filters.status"
				:label="t('dashboard.requests.status')"
				:options="withAll(options.statuses, t('dashboard.requests.all'))"
				class="min-w-44 flex-1"
			/>
			<ViewSwitch class="ms-auto" :view="view" @choose="choose" />
		</div>
		<!-- No requests at all, or none the filters match (Mockup 14 Board 8, CON-Q139) -->
		<template v-if="requests && !requests.length && !editing">
			<NoMatches v-if="listFiltered" class="mt-6" @clear="clearFilters" />
			<p v-else class="mt-8 text-site-muted">{{ t("dashboard.requests.none") }}</p>
		</template>
		<RecordList
			v-if="requests?.length"
			class="mt-6"
			:view="view"
			:columns="[
				t('dashboard.requests.columns.request'),
				t('dashboard.requests.columns.requested'),
				t('dashboard.requests.columns.status'),
				t('dashboard.requests.columns.actions'),
			]"
		>
			<RecordCard
				v-for="request in requests"
				:key="request.name"
				:view="view"
				height="h-[21rem]"
				:expanded="isExpanded(request)"
				:muted="request.read_only"
				:highlight="
					request.status === 'Require Clarification'
						? 'ring-2 ring-brand-red/60'
						: ''
				"
			>
				<template #icon
					><LucideClipboardList class="size-5" aria-hidden="true"
				/></template>
				<template #title>
					<p class="line-clamp-2 font-extrabold text-site-heading">
						{{ request.service_title }}
					</p>
					<p class="mt-0.5 text-caption text-site-muted">
						{{ request.facility_title }} ·
						<span dir="ltr" class="whitespace-nowrap">{{ request.name }}</span>
					</p>
				</template>
				<template #extra>
					<p class="text-caption text-site-muted">
						<template v-if="view === 'grid'"
							>{{ t("dashboard.requests.created") }}: </template
						>{{ formatDate(request.creation) }}
					</p>
				</template>
				<template #badge>
					<span
						:class="[
							'rounded-full px-3 py-1 text-caption font-bold',
							statusBadge(request.status_color),
						]"
						>{{ request.status_label }}</span
					>
				</template>

					<p
						v-if="
							request.status === 'Require Clarification' && threadOpen(request)
						"
						class="mt-3 text-caption font-bold text-brand-red dark:text-brand-red-300"
					>
						{{ t("dashboard.requests.clarify") }}
					</p>

					<!-- A Withdrawn or Rejected request's reason: naqel's Status Reason, whose it is told by the status -->
					<!-- Cut to two lines on the card, whole once it is opened (Mockup 14 Board 2) -->
					<template v-if="request.status_reason" #third>
						<div
							class="mt-1 rounded-xl border-s-4 border-brand-red/70 bg-site-tint px-3 py-2 text-caption text-site-text"
						>
							<b class="block text-label text-site-muted">{{
								request.status === "Withdrawn"
									? t("dashboard.requests.withdrewIt")
									: t("dashboard.requests.rejectedByTeam")
							}}</b>
							<!-- Written in either language: it keeps its own direction -->
							<p
								:class="isExpanded(request) ? 'whitespace-pre-line' : 'line-clamp-2'"
								dir="auto"
							>
								{{ request.status_reason }}
							</p>
						</div>
					</template>
					<p
						v-if="
							isExpanded(request) &&
							(request.status === 'Withdrawn' || request.status === 'Rejected')
						"
						class="mt-3 text-caption text-site-muted"
					>
						{{ t("dashboard.requests.final") }}
						<button
							type="button"
							class="font-bold text-brand-green underline dark:text-brand-leaf"
							@click="raiseAgain(request.facility)"
						>
							{{ t("dashboard.requests.raiseNew") }}</button
						>{{ t("dashboard.requests.fullStop") }}
					</p>

					<BaseNotice v-if="rowError[request.name]" class="mt-3">{{
						rowError[request.name]
					}}</BaseNotice>

					<!-- Withdrawing: a reason is required, on the card (Mockup 03 Board 2) -->
					<div
						v-if="withdrawing === request.name"
						class="mt-4 rounded-2xl border-2 border-brand-red/30 p-5"
					>
						<p class="font-extrabold text-site-heading">
							{{ t("dashboard.requests.withdrawTitle") }}
						</p>
						<label
							:for="`withdraw-${request.name}`"
							class="mb-1.5 mt-3 block text-caption font-bold text-site-heading"
							>{{ t("dashboard.requests.withdrawLabel") }}</label
						>
						<textarea
							:id="`withdraw-${request.name}`"
							v-model="reason"
							rows="3"
							maxlength="4000"
							:aria-invalid="withdrawError ? 'true' : undefined"
							:class="[
								'block w-full rounded-2xl border-2 bg-site-bg px-4 py-3 text-body text-site-text transition',
								'focus:border-brand-green focus:outline-none focus:ring-4 focus:ring-brand-leaf/25 dark:focus:border-brand-leaf',
								withdrawError ? 'border-brand-red' : 'border-site-line',
							]"
						/>
						<p
							v-if="withdrawError"
							class="mt-1.5 text-caption font-bold text-brand-red dark:text-brand-red-300"
						>
							{{ withdrawError }}
						</p>
						<p class="mt-1.5 text-caption text-site-muted">
							{{ t("dashboard.requests.withdrawHint") }}
						</p>
						<div class="mt-4 flex flex-wrap gap-3">
							<BaseButton
								variant="accent"
								:loading="busyRow === request.name"
								@click="withdraw(request.name)"
								>{{ t("dashboard.requests.withdraw") }}</BaseButton
							>
							<BaseButton
								variant="outline"
								:disabled="busyRow === request.name"
								@click="withdrawing = null"
								>{{ t("dashboard.requests.keepIt") }}</BaseButton
							>
						</div>
					</div>

					<!-- Moved on, or ended through its quotation: read only; Details opens it (Mockup 14 Boards 1, 3;
               CON-P021 rule 2, CON-Q136) -->
					<template v-else-if="request.read_only">
						<MovedOnRequest v-if="threads[request.name]" :name="request.name" />
					</template>
					<!-- Sent: its comments with Ozone's team, where the clarification is sent, a note optional
               (CON-P004 rule 4) -->
					<CommentThread
						v-else-if="threadOpen(request)"
						:load="() => getServiceRequest(request.name)"
						:send="(text, files) => clarify(request, text, files)"
						:send-label="t('dashboard.requests.sendClarification')"
						:label="t('dashboard.requests.answerOptional')"
						optional
					/>

				<template #actions>
					<template v-if="request.read_only">
						<span
							class="inline-flex items-center gap-1 text-label font-bold text-site-muted"
						>
							<LucideLock class="size-3.5" aria-hidden="true" />
							{{ t("dashboard.requests.moved.readOnly") }}
						</span>
						<RouterLink
							v-if="request.became"
							:to="becameLink(request.became, locale as LocaleCode)"
							:class="outlineButton"
						>
							{{ t(becameLabel(request.became)) }}
							<span dir="ltr">{{ request.became.name }}</span>
							<LucideArrowRight
								class="size-3.5 rtl:-scale-x-100"
								aria-hidden="true"
							/>
						</RouterLink>
						<button
							type="button"
							:class="outlineButton"
							:aria-expanded="threadOpen(request)"
							@click="threads[request.name] = !threadOpen(request)"
						>
							{{ t("dashboard.requests.moved.details") }}
						</button>
					</template>
					<template v-else-if="withdrawing !== request.name">
						<!-- The team waits for an answer: the thread opens with its answer box, and Change with it
                 (Mockups 14 Board 2, 16 Board 2) -->
						<button
							v-if="request.status === 'Require Clarification'"
							type="button"
							:class="primaryButton"
							:aria-expanded="threadOpen(request)"
							@click="threads[request.name] = !threadOpen(request)"
						>
							<LucideMessageSquare class="size-3.5" aria-hidden="true" />
							{{ t("dashboard.requests.answerOzone") }}
						</button>
						<!-- Changed while Open, Require Clarification or Clarified (naqel's EDITABLE) -->
						<button
							v-if="
								request.can_edit &&
								(request.status !== 'Require Clarification' ||
									threadOpen(request))
							"
							type="button"
							:class="outlineButton"
							:disabled="busyRow === request.name || editing"
							@click="edit(request.name)"
						>
							<LucidePencil class="size-3.5" aria-hidden="true" />
							{{ t("dashboard.requests.change") }}
						</button>
						<button
							v-if="request.status !== 'Require Clarification'"
							type="button"
							:class="outlineButton"
							:aria-expanded="threadOpen(request)"
							@click="threads[request.name] = !threadOpen(request)"
						>
							<LucideMessageSquare class="size-3.5" aria-hidden="true" />
							{{ t("dashboard.requests.comments") }}
						</button>
						<button
							v-if="request.can_withdraw"
							type="button"
							:class="[rowButton, withdrawButton]"
							@click="startWithdraw(request.name)"
						>
							{{ t("dashboard.requests.withdraw") }}
						</button>
						<button
							v-if="
								request.status === 'Withdrawn' || request.status === 'Rejected'
							"
							type="button"
							:class="outlineButton"
							@click="raiseAgain(request.facility)"
						>
							<LucidePlus class="size-3.5" aria-hidden="true" />
							{{ t("dashboard.requests.add") }}
						</button>
					</template>
				</template>
			</RecordCard>
		</RecordList>
	</section>
</template>

<script lang="ts" setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"
import LucideArrowRight from "~icons/lucide/arrow-right"
import LucideClipboardList from "~icons/lucide/clipboard-list"
import LucideFileCheck from "~icons/lucide/file-check"
import LucideLock from "~icons/lucide/lock"
import LucideMessageSquare from "~icons/lucide/message-square"
import LucidePencil from "~icons/lucide/pencil"
import LucidePlus from "~icons/lucide/plus"
import LucideSend from "~icons/lucide/send"
import LucideX from "~icons/lucide/x"

import BaseButton from "@/components/base/BaseButton.vue"
import BaseCard from "@/components/base/BaseCard.vue"
import BaseInput from "@/components/base/BaseInput.vue"
import BaseNotice from "@/components/base/BaseNotice.vue"
import BaseSelect from "@/components/base/BaseSelect.vue"
import CommentThread from "@/components/dashboard/CommentThread.vue"
import DashboardHeading from "@/components/dashboard/DashboardHeading.vue"
import FileField from "@/components/dashboard/FileField.vue"
import MovedOnRequest from "@/components/dashboard/MovedOnRequest.vue"
import NoMatches from "@/components/dashboard/NoMatches.vue"
import RecordCard from "@/components/dashboard/RecordCard.vue"
import RecordList from "@/components/dashboard/RecordList.vue"
import ViewSwitch from "@/components/dashboard/ViewSwitch.vue"
import {
	outlineButton,
	primaryButton,
	rowButton,
} from "@/components/dashboard/rowButtons"
import { refusal, useFormSubmit } from "@/composables/useFormSubmit"
import { useRecordView } from "@/composables/useRecordView"
import { dashboardPath, localePath } from "@/config/site"
import {
	type Option,
	type RequestDetail,
	type RequestForm,
	type RequestOptions,
	type RequestStatus,
	type RequestWasteType,
	type ServiceRequest,
	clarifyRequest,
	getRequestForm,
	getRequestOptions,
	getServiceRequest,
	getServiceRequests,
	saveServiceRequest,
	withdrawServiceRequest,
} from "@/services/portal"
import type { LocaleCode } from "@/types"
import { becameLabel, becameLink } from "@/utils/became"
import { durationBetween, minimumEndDate } from "@/utils/duration"
import { withAll } from "@/utils/options"
import { statusBadge } from "@/utils/status"

const { t, locale } = useI18n()
const route = useRoute()
const { view, choose } = useRecordView("requests")

const requests = ref<ServiceRequest[] | null>(null)
const options = ref<RequestOptions | null>(null)
const failed = ref(false)
/** The success message's key: a request sent, changed, clarified or withdrawn. */
const sent = ref("")
const filters = reactive({ facility: "", service_type: "", status: "" })
const filtered = computed(() => Object.values(filters).some(Boolean))
/** Whether the list shown was fetched with a filter: empty, it then says nothing matches, not that there are none. */
const listFiltered = ref(false)
const facilitiesLink = computed(() =>
	localePath(`${dashboardPath}/facilities`, locale.value as LocaleCode),
)

onMounted(async () => {
	try {
		;[requests.value, options.value] = await Promise.all([
			getServiceRequests(),
			getRequestOptions(),
		])
	} catch {
		failed.value = true
		return
	}
	// Opened from a facility's "Request a service": the form starts on that facility.
	const facility =
		typeof route.query.facility === "string" ? route.query.facility : ""
	if (facility && options.value.facilities.some((f) => f.value === facility))
		open(facility)
})

// Each filter change fetches anew; only the latest call's answer is shown. A reset after sending
// already has the fresh list, so it doesn't fetch again.
let fetches = 0
let skipFetch = false
watch(filters, async () => {
	if (skipFetch) {
		skipFetch = false
		return
	}
	const call = ++fetches
	const asked = Object.entries(filters).filter(([, value]) => value)
	try {
		const result = await getServiceRequests(Object.fromEntries(asked))
		if (call === fetches) {
			requests.value = result
			listFiltered.value = asked.length > 0
		}
	} catch {
		if (call === fetches) failed.value = true
	}
})

// A request opened: its comments with Ozone's team, or for one that moved on, its details.
const threads = reactive<Record<string, boolean>>({})
function threadOpen(request: ServiceRequest): boolean {
	return Boolean(threads[request.name])
}
/** Whether a request takes a row of its own: something is open or said below it. */
function isExpanded(request: ServiceRequest): boolean {
	return (
		threadOpen(request) ||
		withdrawing.value === request.name ||
		Boolean(rowError[request.name])
	)
}

/** The producer's answer to the team's clarification, a note optional: the request is Clarified at once (the team
 *  asks again or quotes it), and its thread stays open on the answer. */
async function clarify(request: ServiceRequest, text: string, files: string[]) {
	const detail = await clarifyRequest(request.name, text, files)
	request.status = detail.status
	request.status_label = detail.status_label
	request.status_color = detail.status_color
	request.can_edit = detail.can_edit
	request.can_withdraw = detail.can_withdraw
	threads[request.name] = true
	return detail
}

// Withdrawing a request, with its reason (CON-P004 rule 5). The reason is checked here in the producer's words;
// naqel requires it too.
const withdrawButton =
	"border-2 border-brand-red/35 text-brand-red hover:bg-brand-red/10 dark:text-brand-red-300"
const withdrawing = ref<string | null>(null)
const reason = ref("")
const withdrawError = ref("")

function startWithdraw(name: string) {
	withdrawing.value = name
	reason.value = ""
	withdrawError.value = ""
	delete rowError[name]
}

async function withdraw(name: string) {
	withdrawError.value = reason.value.trim()
		? ""
		: t("dashboard.requests.withdrawRequired")
	if (withdrawError.value) return
	busyRow.value = name
	try {
		const result = await withdrawServiceRequest(name, reason.value.trim())
		showList(result.requests)
		withdrawing.value = null
		sent.value = "dashboard.requests.withdrawn"
	} catch (error) {
		withdrawError.value = refusal(error, t)
	} finally {
		busyRow.value = null
	}
}

/** An ended request is final: a new one is raised for its facility. */
function raiseAgain(facility: string) {
	open(facility)
	window.scrollTo({ top: 0, behavior: "smooth" })
}

// A row busy opening its form, and a row's refusal.
const busyRow = ref<string | null>(null)
const rowError = reactive<Record<string, string>>({})

/** A list fresh from the server (all requests): the filters are cleared without fetching again. */
function showList(list: ServiceRequest[]) {
	fetches++ // an older filter fetch still running mustn't replace this list
	if (Object.values(filters).some(Boolean)) {
		skipFetch = true
		clearFilters()
	}
	requests.value = list
	listFiltered.value = false
}

function clearFilters() {
	Object.assign(filters, { facility: "", service_type: "", status: "" })
}

function formatDate(value: string): string {
	return new Intl.DateTimeFormat(locale.value, { dateStyle: "medium" }).format(
		new Date(value.replace(" ", "T")),
	)
}

// The form: a new request, or a request being changed (editingName): Open, Require Clarification or Clarified.
const editing = ref(false)
const editingName = ref<string | null>(null)
const editingStatus = ref<RequestStatus | null>(null)
/** Changing a request the team asked to clarify: facility and service locked, the conversation above. */
const inClarification = computed(
	() => editingStatus.value === "Require Clarification",
)
const loadEditing = () => getServiceRequest(editingName.value as string)
/** What the form does once saved: nothing more, or send the clarification. */
const action = ref<"save" | "clarify">("save")
/** A request's values, applied once its facility and service have loaded the form. */
let prefill: RequestDetail["values"] | null = null
const spec = ref<RequestForm | null>(null)
const formFailed = ref("")
const draft = reactive(blank())
const parts = reactive<Record<string, string>>({})
/** Each waste type's wastes, as chosen: its defaults to start with, then those the producer adds. */
const chosen = reactive<Record<string, string[]>>({})
/** The required document, when the facility has none on file: one of the service's, numbered and uploaded. */
const doc = reactive(blankDocument())

function blankDocument() {
	return {
		key: "",
		document_number: "",
		credential: null as string | null,
		issue_date: "",
		expiry_date: "",
	}
}
const documentOptions = computed(() =>
	(spec.value?.documents.required ?? []).map((d) => ({
		value: `${d.credential_type}::${d.document_type}`,
		label: d.label,
	})),
)
const documentType = computed(() =>
	spec.value?.documents.required.find(
		(d) => `${d.credential_type}::${d.document_type}` === doc.key,
	),
)
const documentNeeded = computed(
	() =>
		Boolean(spec.value?.documents.required.length) &&
		!spec.value?.documents.on_file,
)

function blank() {
	return {
		facility: "",
		service_type: "",
		facility_uom: "",
		facility_measurement: "",
		start_date: "",
		end_date: "",
		license_status: "",
		license_no: "",
		license_document: "" as string | null,
	}
}

function open(facility = "") {
	Object.assign(draft, blank(), { facility })
	editingName.value = null
	editingStatus.value = null
	withdrawing.value = null
	prefill = null
	spec.value = null
	formFailed.value = ""
	sent.value = ""
	form.reset()
	editing.value = true
}

/** Change a request while Open, Require Clarification or Clarified: the form opens on its values. */
async function edit(name: string) {
	busyRow.value = name
	delete rowError[name]
	let detail: RequestDetail
	try {
		detail = await getServiceRequest(name)
	} catch (error) {
		rowError[name] = refusal(error, t)
		return
	} finally {
		busyRow.value = null
	}
	const values = detail.values
	open()
	editingName.value = name
	editingStatus.value = detail.status
	prefill = values
	Object.assign(draft, {
		facility: values.facility,
		service_type: values.service_type,
		start_date: values.start_date ?? "",
		end_date: values.end_date ?? "",
		license_status: values.license_status ?? "",
		license_no: values.license_no ?? "",
		license_document: values.license_document,
	})
	window.scrollTo({ top: 0, behavior: "smooth" })
}

/** A request's own size and wastes, once the form for its facility and service is known. */
async function applyPrefill(result: RequestForm) {
	const values = prefill
	prefill = null
	if (!values) return
	if (result.uoms.some((u) => u.value === values.facility_uom))
		draft.facility_uom = values.facility_uom ?? ""
	draft.facility_measurement = values.facility_measurement
		? String(values.facility_measurement)
		: ""
	for (const row of values.waste_types) {
		if (row.waste_type in chosen) chosen[row.waste_type] = [...row.wastes]
	}
	await nextTick() // after the unit's own reset of its parts
	for (const part of values.facility_uoms)
		parts[part.uom] = String(part.uom_value)
}

/** A Duration-Based service's earliest end date: the end date starts there, or moves up to it. */
const minimumEnd = computed(() =>
	minimumEndDate(draft.start_date, spec.value?.minimum_period ?? null),
)
watch(minimumEnd, (minimum) => {
	if (minimum && (!draft.end_date || draft.end_date < minimum))
		draft.end_date = minimum
})

/** The service's duration, from its dates (naqel sets the same on save). */
const duration = computed(() =>
	durationBetween(draft.start_date, draft.end_date),
)
const durationUnit = computed(() => {
	const uom = duration.value?.uom
	return uom
		? (spec.value?.duration_uoms.find((u) => u.value === uom)?.label ?? uom)
		: ""
})

/** The chosen unit, and whether it is measured part by part. */
const unit = computed(
	() => spec.value?.uoms.find((u) => u.value === draft.facility_uom) ?? null,
)

// A facility and a service decide how the request is measured.
watch(
	() => [draft.facility, draft.service_type] as const,
	async ([facility, serviceType]) => {
		spec.value = null
		formFailed.value = ""
		if (!facility || !serviceType) return
		try {
			const result = await getRequestForm(
				facility,
				serviceType,
				editingName.value,
			)
			if (draft.facility !== facility || draft.service_type !== serviceType)
				return
			spec.value = result
			draft.facility_uom = result.uoms[0]?.value ?? ""
			for (const key of Object.keys(chosen)) delete chosen[key]
			for (const type of result.waste_types)
				chosen[type.waste_type] = type.defaults.map((waste) => waste.value)
			Object.assign(doc, blankDocument())
			if (
				prefill?.facility === facility &&
				prefill.service_type === serviceType
			)
				await applyPrefill(result)
			else prefill = null
		} catch (error) {
			formFailed.value = refusal(error, t)
		}
	},
)
watch(unit, () => {
	for (const key of Object.keys(parts)) delete parts[key]
})

/** The wastes a type can still take: its own, less those already chosen. */
function addable(type: RequestWasteType): Option[] {
	const taken = new Set(chosen[type.waste_type] ?? [])
	return type.wastes.filter((waste) => !taken.has(waste.value))
}

/** A default waste the service keeps (it can't be removed). */
function isLocked(type: RequestWasteType, name: string): boolean {
	return (
		Boolean(spec.value?.defaults_locked) &&
		type.defaults.some((waste) => waste.value === name)
	)
}

function wasteLabel(type: RequestWasteType, name: string): string {
	const known = [...type.defaults, ...type.wastes]
	return known.find((waste) => waste.value === name)?.label ?? name
}

function addWaste(wasteType: string, name: string) {
	if (name && !chosen[wasteType]?.includes(name)) chosen[wasteType]?.push(name)
}

function removeWaste(wasteType: string, name: string) {
	chosen[wasteType] = (chosen[wasteType] ?? []).filter(
		(waste) => waste !== name,
	)
}

/** A size: above zero, and whole when the unit counts things. */
function sizeError(value: string, whole: 0 | 1): string | undefined {
	const number = Number(value)
	if (!value || !(number > 0)) return t("dashboard.requests.positive")
	if (whole && !Number.isInteger(number))
		return t("dashboard.requests.wholeNumber")
	return undefined
}

const form = useFormSubmit<string>({
	validate: () => {
		const errors: Record<string, string> = {}
		const required = t("auth.errors.required")
		if (!draft.facility) errors.facility = required
		if (!draft.service_type) errors.service_type = required
		if (!spec.value) return errors
		if (unit.value && !unit.value.composite) {
			const error = sizeError(
				draft.facility_measurement,
				unit.value.whole_number,
			)
			if (error) errors.facility_measurement = error
		}
		for (const part of unit.value?.composite ? unit.value.parts : []) {
			const error = sizeError(parts[part.value] ?? "", part.whole_number)
			if (error) errors[`part:${part.value}`] = error
		}
		if (!draft.start_date) errors.start_date = required
		for (const type of spec.value.waste_types) {
			if (!(chosen[type.waste_type] ?? []).length)
				errors[`wastes:${type.waste_type}`] = t(
					"dashboard.requests.wasteRequired",
				)
		}
		if (documentNeeded.value) {
			if (!doc.key) errors["document:type"] = required
			if (!doc.document_number.trim()) errors["document:number"] = required
			if (!doc.credential)
				errors["document:file"] = t("dashboard.facilities.fileRequired")
		}
		if (spec.value.has_end_date) {
			if (!draft.end_date) errors.end_date = required
			else if (draft.start_date && draft.end_date < draft.start_date)
				errors.end_date = t("dashboard.requests.endBeforeStart")
			else if (minimumEnd.value && draft.end_date < minimumEnd.value)
				errors.end_date = t("dashboard.requests.endBeforeMinimum")
		}
		if (spec.value.grants_license && !draft.license_status)
			errors.license_status = required
		if (draft.license_status === "Renewal" && !draft.license_no.trim())
			errors.license_no = required
		return errors
	},
	send: async () => {
		const composite = unit.value?.composite
		const renewal =
			Boolean(spec.value?.grants_license) && draft.license_status === "Renewal"
		const result = await saveServiceRequest({
			name: editingName.value ?? undefined,
			clarify: action.value === "clarify",
			facility: draft.facility,
			service_type: draft.service_type,
			facility_uom: draft.facility_uom,
			facility_measurement: composite
				? null
				: Number(draft.facility_measurement),
			facility_uoms: composite
				? (unit.value?.parts ?? []).map((part) => ({
						uom: part.value,
						uom_value: Number(parts[part.value]),
					}))
				: undefined,
			start_date: draft.start_date,
			end_date: spec.value?.has_end_date ? draft.end_date : null,
			license_status: draft.license_status || undefined,
			// A renewal's number and document only: switching back to a new issue drops them.
			license_no: renewal ? draft.license_no.trim() || undefined : undefined,
			license_document: renewal ? draft.license_document || null : null,
			waste_types: (spec.value?.waste_types ?? []).map((type) => ({
				waste_type: type.waste_type,
				wastes: chosen[type.waste_type] ?? [],
			})),
			document:
				documentNeeded.value && documentType.value
					? {
							credential_type: documentType.value.credential_type,
							document_type: documentType.value.document_type,
							document_number: doc.document_number.trim(),
							credential: doc.credential,
							issue_date: doc.issue_date || null,
							expiry_date: doc.expiry_date || null,
						}
					: undefined,
		})
		showList(result.requests)
	},
})

/** The success message's key: a new request sent, one changed (in Require Clarification, its clarification still
 *  to send), or its clarification sent (Mockup 16 Boards 1, 3). */
const DONE = {
	sent: "dashboard.requests.sent",
	changed: "dashboard.requests.changed",
	saveInClarification: "dashboard.requests.changesSaved",
	clarify: "dashboard.requests.clarified",
} as const

async function send(next: "save" | "clarify") {
	action.value = next
	const done =
		next === "clarify"
			? DONE.clarify
			: inClarification.value
				? DONE.saveInClarification
				: editingName.value
					? DONE.changed
					: DONE.sent
	if (await form.submit()) {
		editing.value = false
		editingName.value = null
		editingStatus.value = null
		sent.value = done
	}
}
</script>
