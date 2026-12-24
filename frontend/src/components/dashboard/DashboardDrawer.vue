<template>
  <!-- The sidebar below the desktop's width (Mockup 03 Board 4): a modal drawer from the reading start. A modal
       <dialog>, so the browser keeps the focus in it, closes it on Escape and gives the focus back to the menu's
       button. A link in it, or a tap outside, closes it. -->
  <dialog
    id="dashboard-drawer"
    ref="dialog"
    :aria-label="t('dashboard.nav.label')"
    class="fixed inset-y-0 end-auto start-0 m-0 h-dvh max-h-none w-[18.75rem] max-w-[85vw] bg-site-bg p-0 text-site-heading backdrop:bg-black/45 lg:hidden"
    @click="onClick"
    @close="open = false"
  >
    <div v-if="open" class="flex min-h-full flex-col">
      <slot />
    </div>
  </dialog>
</template>

<script lang="ts" setup>
import { useMediaQuery, useScrollLock } from "@vueuse/core"
import { ref, watch } from "vue"
import { useI18n } from "vue-i18n"
import { useRoute } from "vue-router"

const open = defineModel<boolean>("open", { required: true })

const { t } = useI18n()
const route = useRoute()
const dialog = ref<HTMLDialogElement | null>(null)
const locked = useScrollLock(document.body)

watch(open, (value) => {
	if (value) dialog.value?.showModal()
	else dialog.value?.close()
	locked.value = value
})

// The browser's back button leaves no drawer open over the page it brings
watch(
	() => route.path,
	() => {
		open.value = false
	},
)

// On a desktop's width the sidebar stands at the side; a modal left open would block the page
const wide = useMediaQuery("(min-width: 1024px)")
watch(wide, (value) => {
	if (value) open.value = false
})

/** The dialog itself is its backdrop: whatever is inside it covers it. */
function onClick(event: MouseEvent) {
	const target = event.target as HTMLElement
	if (target === dialog.value || target.closest("a")) open.value = false
}
</script>
