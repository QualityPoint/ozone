<template>
	<!-- A record page's filters, with the grid or list switch at their end (Mockup 14 Boards 4, 5) -->
	<div class="flex flex-wrap items-end gap-3">
		<BaseSelect
			v-model="facility"
			:label="t('dashboard.requests.facility')"
			:options="withAll(facilities, t('dashboard.requests.all'))"
			class="min-w-44 flex-1"
		/>
		<BaseSelect
			v-model="status"
			:label="t('dashboard.requests.status')"
			:options="withAll(statuses, t('dashboard.requests.all'))"
			class="min-w-44 flex-1"
		/>
		<ViewSwitch class="ms-auto" :view="view" @choose="(next) => emit('choose', next)" />
	</div>
</template>

<script lang="ts" setup>
import { useI18n } from "vue-i18n"

import BaseSelect from "@/components/base/BaseSelect.vue"
import ViewSwitch from "@/components/dashboard/ViewSwitch.vue"
import type { Option, RecordView } from "@/services/portal"
import { withAll } from "@/utils/options"

defineProps<{ facilities: Option[]; statuses: Option[]; view: RecordView }>()
const emit = defineEmits<{ choose: [view: RecordView] }>()
const facility = defineModel<string>("facility", { required: true })
const status = defineModel<string>("status", { required: true })
const { t } = useI18n()
</script>
