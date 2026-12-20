<template>
	<!-- The producer's facilities (ozone/portal/facilities.py), each one site on its own (naqel's CON-P012, mockup 12):
       its activity, its address, its address document and a pin (its rating is the desk's own, never shown here). Its
       documents come with the services it requests (the request form). -->
	<section>
		<DashboardHeading
			:eyebrow="t('dashboard.nav.groups.operations')"
			:title="t('dashboard.nav.facilities')"
			:intro="t('dashboard.facilities.intro')"
		>
			<div class="flex flex-wrap items-center gap-3">
				<BaseButton v-if="!editing && settings" @click="edit(null)">
					<LucidePlus class="size-4" aria-hidden="true" />
					{{ t("dashboard.facilities.add") }}
				</BaseButton>
				<ViewSwitch :view="view" @choose="choose" />
			</div>
		</DashboardHeading>
		<BaseNotice v-if="failed" class="mt-8">{{ t("dashboard.loadFailed") }}</BaseNotice>
		<!-- The first step: a new producer starts here, with the form open -->
		<BaseNotice v-if="first && editing" kind="success" class="mt-8">{{
			t("dashboard.facilities.firstStep")
		}}</BaseNotice>
		<!-- Then the next one: a service for the facility just registered -->
		<BaseNotice v-if="created && !editing" kind="success" class="mt-8">
			{{ t("dashboard.facilities.firstSaved") }}
			<RouterLink
				:to="requestLink(created)"
				class="ms-1 font-bold text-brand-green underline dark:text-brand-leaf"
			>
				{{ t("dashboard.facilities.requestService") }}
			</RouterLink>
		</BaseNotice>

		<BaseCard
			v-if="editing && settings"
			as="form"
			class="mt-8 p-6"
			novalidate
			@submit.prevent="saveForm"
		>
			<h2 class="text-title font-extrabold text-site-heading">
				{{
					draft.name
						? t("dashboard.facilities.editTitle")
						: t("dashboard.facilities.addTitle")
				}}
			</h2>
			<BaseNotice v-if="form.notice.value" :kind="form.notice.value.kind" class="mt-4">{{
				form.notice.value.text
			}}</BaseNotice>
			<div class="mt-5 grid gap-5 md:grid-cols-2">
				<BaseInput
					v-model="draft.facility_name"
					:label="t('dashboard.facilities.name')"
					:error="form.errors.value.facility_name"
					required
				/>
				<IsicPicker
					:key="formKey"
					v-model="draft.isic_classification"
					:initial="draftIsic"
					:label="t('dashboard.facilities.isic')"
					:error="form.errors.value.isic_classification"
				/>
			</div>

			<h3 class="mt-8 text-body-lg font-extrabold text-site-heading">
				{{ t("dashboard.facilities.address") }}
			</h3>
			<div class="mt-4 grid gap-5 md:grid-cols-2">
				<!-- The region (Naqel Settings): it fills the city and the district -->
				<RegionPicker
					v-if="settings.requires_region"
					:key="formKey"
					v-model="draft.region"
					:label="regionLabel"
					:chosen="draftRegion"
					:error="form.errors.value.region"
					class="md:col-span-2"
					@pick="applyRegion"
				/>
				<BaseInput
					v-model="draft.street"
					:label="t('dashboard.facilities.street')"
					:error="form.errors.value.street"
					autocomplete="address-line1"
					required
				/>
				<BaseInput
					v-model="draft.building_no"
					:label="t('dashboard.facilities.buildingNo')"
					dir="ltr"
				/>
				<BaseInput
					v-model="draft.secondary_no"
					:label="t('dashboard.facilities.secondaryNo')"
					dir="ltr"
				/>
				<!-- At the District level the region is the district (the server fills it from the region) -->
				<BaseInput
					v-if="settings.region_level !== 'District'"
					v-model="draft.district"
					:label="t('dashboard.facilities.district')"
					:readonly="regionFills.district"
				/>
				<BaseInput
					v-model="draft.city"
					:label="t('dashboard.facilities.city')"
					:error="form.errors.value.city"
					autocomplete="address-level2"
					:readonly="regionFills.city"
					required
				/>
				<BaseInput
					v-model="draft.pincode"
					:label="t('dashboard.facilities.pincode')"
					autocomplete="postal-code"
					dir="ltr"
				/>
				<BaseInput
					v-model="draft.country"
					:label="t('dashboard.facilities.country')"
					:error="form.errors.value.country"
					autocomplete="country-name"
					required
				/>
				<!-- Required while Naqel Settings' "Requires Address Document Upload" is on (naqel's Facility enforces it) -->
				<div class="md:col-span-2">
					<FileField
						v-model="draft.address_document"
						:label="t('dashboard.facilities.addressDocument')"
						:error="form.errors.value.address_document"
					/>
					<p class="mt-1.5 text-caption text-site-muted">
						{{ t("dashboard.facilities.addressDocumentHint") }}
					</p>
				</div>
			</div>

			<h3 class="mt-8 text-body-lg font-extrabold text-site-heading">
				{{ t("dashboard.facilities.map") }}
			</h3>
			<div class="mt-4 grid gap-5">
				<BaseInput
					v-model="draft.google_maps_location"
					:label="t('dashboard.facilities.location')"
					dir="ltr"
					autocomplete="off"
				/>
				<p class="-mt-3 text-caption text-site-muted">
					{{ t("dashboard.facilities.locationHint") }}
				</p>
				<FacilityMap
					v-model:latitude="draft.latitude"
					v-model:longitude="draft.longitude"
					:label="t('dashboard.facilities.map')"
					:hint="t('dashboard.facilities.mapHint')"
					:center="settings.map"
					:error="form.errors.value.pin"
				/>
			</div>

			<div class="mt-8 flex gap-3">
				<BaseButton type="submit" :loading="form.busy.value">{{
					t("dashboard.save")
				}}</BaseButton>
				<BaseButton variant="outline" @click="editing = false">{{
					t("dashboard.cancel")
				}}</BaseButton>
			</div>
		</BaseCard>

		<p v-if="facilities && !facilities.length && !editing" class="mt-8 text-site-muted">
			{{ t("dashboard.facilities.none") }}
		</p>
		<RecordList
			v-if="facilities?.length"
			class="mt-8"
			:view="view"
			:columns="[
				t('dashboard.facilities.columns.facility'),
				t('dashboard.facilities.columns.activity'),
				t('dashboard.facilities.columns.location'),
				t('dashboard.facilities.columns.actions'),
			]"
		>
			<RecordCard
				v-for="facility in facilities"
				:key="facility.name"
				:view="view"
				height="h-[16rem]"
				:expanded="shown === facility.name"
			>
				<template #icon><LucideStore class="size-5" aria-hidden="true" /></template>
				<template #title>
					<p class="line-clamp-2 font-extrabold text-site-heading">
						{{ facility.facility_name }}
					</p>
				</template>
				<template #extra>
					<p v-if="facility.isic_title" class="line-clamp-2 text-caption text-site-muted">
						{{ facility.isic_title }}
					</p>
				</template>
				<template #third>
					<p class="flex flex-wrap items-center gap-x-3 gap-y-1 text-caption text-site-muted">
						<span v-if="facility.latitude" class="inline-flex items-center gap-1">
							<LucideMapPin class="size-4" aria-hidden="true" />
							{{ facility.region_title ?? t("dashboard.facilities.pinned") }}
						</span>
						<span v-if="facility.city">{{
							[facility.district, facility.city]
								.filter(Boolean)
								.join(t("dashboard.separator"))
						}}</span>
					</p>
				</template>
				<template #actions>
					<RouterLink :to="requestLink(facility.name)" :class="outlineButton">
						<LucideClipboardPlus class="size-3.5" aria-hidden="true" />
						{{ t("dashboard.facilities.requestService") }}
					</RouterLink>
					<button
						type="button"
						class="grid size-9 place-items-center rounded-full text-site-muted transition hover:bg-site-hover hover:text-site-heading"
						:aria-label="t('dashboard.facilities.activity')"
						:title="t('dashboard.facilities.activity')"
						:aria-expanded="shown === facility.name"
						@click="toggleActivity(facility.name)"
					>
						<LucideHistory class="size-4" aria-hidden="true" />
					</button>
					<button
						type="button"
						class="grid size-9 place-items-center rounded-full text-site-muted transition hover:bg-site-hover hover:text-site-heading"
						:aria-label="t('dashboard.edit')"
						:title="t('dashboard.edit')"
						:disabled="editing"
						@click="edit(facility)"
					>
						<LucidePencil class="size-4" aria-hidden="true" />
					</button>
				</template>

				<div
					v-if="shown === facility.name"
					class="mt-4 border-t-2 border-site-line pt-4"
				>
					<p
						v-if="activityFailed"
						class="text-caption font-bold text-red-600 dark:text-red-400"
					>
						{{ t("dashboard.loadFailed") }}
					</p>
					<p v-else-if="!activity" class="text-caption text-site-muted">…</p>
					<p v-else-if="!activityRows.length" class="text-caption text-site-muted">
						{{ t("dashboard.facilities.activityNone") }}
					</p>
					<dl v-else class="grid gap-3 text-caption sm:grid-cols-2">
						<div v-for="group in activityRows" :key="group.kind">
							<dt class="font-bold text-site-heading">
								{{ t(`dashboard.facilities.activityKinds.${group.kind}`) }}
							</dt>
							<dd
								v-for="row in group.rows"
								:key="row.name"
								class="mt-1 flex justify-between gap-3 text-site-muted"
							>
								<span dir="ltr">{{ row.name }}</span>
								<span
									:class="[
										'rounded-full px-2 py-0.5 font-bold',
										statusBadge(row.status_color),
									]"
									>{{ row.status_label }}</span
								>
							</dd>
						</div>
					</dl>
				</div>
			</RecordCard>
		</RecordList>
	</section>
</template>

<script lang="ts" setup>
import { computed, onMounted, reactive, ref, watch } from "vue"
import { useI18n } from "vue-i18n"
import LucideClipboardPlus from "~icons/lucide/clipboard-plus"
import LucideHistory from "~icons/lucide/history"
import LucideMapPin from "~icons/lucide/map-pin"
import LucidePencil from "~icons/lucide/pencil"
import LucidePlus from "~icons/lucide/plus"
import LucideStore from "~icons/lucide/store"

import BaseButton from "@/components/base/BaseButton.vue"
import BaseCard from "@/components/base/BaseCard.vue"
import BaseInput from "@/components/base/BaseInput.vue"
import BaseNotice from "@/components/base/BaseNotice.vue"
import DashboardHeading from "@/components/dashboard/DashboardHeading.vue"
import FacilityMap from "@/components/dashboard/FacilityMap.vue"
import FileField from "@/components/dashboard/FileField.vue"
import IsicPicker from "@/components/dashboard/IsicPicker.vue"
import RecordCard from "@/components/dashboard/RecordCard.vue"
import RecordList from "@/components/dashboard/RecordList.vue"
import RegionPicker from "@/components/dashboard/RegionPicker.vue"
import ViewSwitch from "@/components/dashboard/ViewSwitch.vue"
import { outlineButton } from "@/components/dashboard/rowButtons"
import { useFormSubmit } from "@/composables/useFormSubmit"
import { useRecordView } from "@/composables/useRecordView"
import { dashboardPath, localePath } from "@/config/site"
import {
	type Facility,
	type FacilityActivity,
	type FacilityInput,
	type FacilitySettings,
	type RegionOption,
	getFacilities,
	getFacilityActivity,
	getFacilitySettings,
	regionAt,
	saveFacility,
} from "@/services/portal"
import { useUserStore } from "@/stores/user"
import type { LocaleCode } from "@/types"
import { statusBadge } from "@/utils/status"

const { t, locale } = useI18n()
const { view, choose } = useRecordView("facilities")

const user = useUserStore()
const facilities = ref<Facility[] | null>(null)
/** The producer has no facility yet: this page is its first step (guards.ts sends it here). */
const first = ref(false)
/** The first facility, once saved: the next step is a service for it. */
const created = ref<string | null>(null)
const settings = ref<FacilitySettings | null>(null)
const failed = ref(false)

onMounted(async () => {
	try {
		;[facilities.value, settings.value] = await Promise.all([
			getFacilities(),
			getFacilitySettings(),
		])
	} catch {
		failed.value = true
		return
	}
	if (!facilities.value.length) {
		first.value = true
		edit(null)
	}
})

function requestLink(facility: string) {
	return {
		path: localePath(`${dashboardPath}/requests`, locale.value as LocaleCode),
		query: { facility },
	}
}

// What a facility has led to, shown under it on demand.
const shown = ref<string | null>(null)
const activity = ref<FacilityActivity | null>(null)
const activityFailed = ref(false)
const activityRows = computed(() =>
	activity.value
		? (["requests", "quotations", "contracts", "operation_orders"] as const)
				.map((kind) => ({ kind, rows: activity.value?.[kind] ?? [] }))
				.filter((group) => group.rows.length)
		: [],
)

async function toggleActivity(name: string) {
	if (shown.value === name) {
		shown.value = null
		return
	}
	shown.value = name
	activity.value = null
	activityFailed.value = false
	try {
		const result = await getFacilityActivity(name)
		if (shown.value === name) activity.value = result
	} catch {
		if (shown.value === name) activityFailed.value = true
	}
}

// The form.
const editing = ref(false)
/** A new key per opened form, so the activity picker starts over each time. */
const formKey = ref(0)
const draft = reactive<FacilityInput>(blank())
const draftIsic = ref<string | null>(null)
/** The region field is named by the level Naqel Settings picks it at (District, City…). */
const regionLevels = ["Region", "City", "Municipality", "District"] as const
const regionLabel = computed(() => {
	const level = settings.value?.region_level
	return regionLevels.find((l) => l === level)
		? t(`dashboard.facilities.regionLevels.${level}`)
		: t("dashboard.facilities.region")
})
/** The chosen region as the picker shows it. */
const draftRegion = ref<string | null>(null)
/** The address parts the chosen region fills: read only then (the server sets them from the region too). */
const regionFills = reactive({ city: false, district: false })

function applyRegion(region: RegionOption) {
	draft.region = region.value
	draftRegion.value = [region.label, ...region.within].join(
		t("dashboard.separator"),
	)
	regionFills.city = Boolean(region.city)
	regionFills.district = Boolean(region.district)
	if (region.city) draft.city = region.city
	if (region.district) draft.district = region.district
}

// A pin dropped on the map picks the region it falls in (the producer can still choose another)
watch(
	() => [draft.latitude, draft.longitude] as const,
	async ([latitude, longitude], before) => {
		if (!editing.value || !settings.value?.requires_region) return
		if (latitude == null || longitude == null) return
		if (before && before[0] === latitude && before[1] === longitude) return
		const region = await regionAt(latitude, longitude).catch(() => null)
		if (region && draft.latitude === latitude && draft.longitude === longitude)
			applyRegion(region)
	},
)
/** The address document the facility had when the form opened: a saved one can't remove it (naqel's Facility). */
const savedAddressDocument = ref<string | null>(null)

function blank(): FacilityInput {
	return {
		facility_name: "",
		isic_classification: "",
		region: "",
		google_maps_location: "",
		latitude: null,
		longitude: null,
		street: "",
		building_no: "",
		secondary_no: "",
		district: "",
		city: "",
		pincode: "",
		country: settings.value?.country ?? "",
		address_document: null,
	}
}

/** Opens the form: a facility to edit, or a new one. */
function edit(facility: Facility | null) {
	Object.assign(draft, blank(), { name: undefined })
	if (facility) {
		Object.assign(draft, {
			name: facility.name,
			facility_name: facility.facility_name,
			isic_classification: facility.isic_classification,
			region: facility.region ?? "",
			google_maps_location: facility.google_maps_location ?? "",
			latitude: facility.latitude,
			longitude: facility.longitude,
			street: facility.street ?? "",
			building_no: facility.building_no ?? "",
			secondary_no: facility.secondary_no ?? "",
			district: facility.district ?? "",
			city: facility.city ?? "",
			pincode: facility.pincode ?? "",
			country: facility.country ?? settings.value?.country ?? "",
			address_document: facility.address_document ?? null,
		})
		draftIsic.value = facility.isic_title
		draftRegion.value = facility.region_title
		Object.assign(regionFills, {
			city: Boolean(facility.region),
			district: false,
		})
	} else {
		draftIsic.value = null
		draftRegion.value = null
		Object.assign(regionFills, { city: false, district: false })
	}
	savedAddressDocument.value = facility?.address_document ?? null
	form.reset()
	formKey.value++
	editing.value = true
}

const form = useFormSubmit<string>({
	validate: () => {
		const errors: Record<string, string> = {}
		const required = t("auth.errors.required")
		if (!draft.facility_name.trim()) errors.facility_name = required
		if (!draft.isic_classification)
			errors.isic_classification = t("dashboard.facilities.isicPick")
		if (!draft.street.trim()) errors.street = required
		if (!draft.city.trim()) errors.city = required
		if (settings.value?.requires_region && !draft.region)
			errors.region = t("dashboard.facilities.regionPick")
		if (!draft.country.trim()) errors.country = required
		const pinned =
			draft.google_maps_location.trim() ||
			(draft.latitude != null && draft.longitude != null)
		if (settings.value?.requires_pin && !pinned)
			errors.pin = t("dashboard.facilities.pinRequired")
		// While Naqel Settings requires it: a new facility gives it, a saved one keeps the one it has (a facility saved
		// before without one may stay so until it gets one)
		const needsDocument = !draft.name || savedAddressDocument.value
		if (
			settings.value?.requires_address_document &&
			needsDocument &&
			!draft.address_document
		)
			errors.address_document = t(
				"dashboard.facilities.addressDocumentRequired",
			)
		return errors
	},
	send: async () => {
		const result = await saveFacility({
			...draft,
			google_maps_location: draft.google_maps_location.trim(),
		})
		facilities.value = result.facilities
		if (first.value) {
			first.value = false
			created.value = result.name
			// The session's count, so the overview opens again
			user.reload().catch(() => {})
		}
	},
})

async function saveForm() {
	if (await form.submit()) editing.value = false
}
</script>
