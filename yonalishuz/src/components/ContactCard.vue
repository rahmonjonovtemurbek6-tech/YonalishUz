<script setup>
import { onMounted, reactive, ref } from 'vue'
import { getMyContacts, sendContact } from '../api'
import { showToast } from '../store'

const items = ref([])
const sending = ref(false)
const form = reactive({ mavzu: '', xabar: '' })
const holatLabel = { new: 'Koʻrib chiqilmoqda', answered: 'Javob berildi', closed: 'Yopilgan' }

async function load() {
  try {
    items.value = await getMyContacts()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function submit() {
  if (sending.value) return
  sending.value = true
  try {
    await sendContact({ mavzu: form.mavzu, xabar: form.xabar })
    Object.assign(form, { mavzu: '', xabar: '' })
    showToast('Murojaatingiz yuborildi')
    await load()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    sending.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-4 sm:p-5 space-y-4">
    <div>
      <h2 class="font-bold text-slate-900 dark:text-white">Adminga murojaat</h2>
      <p class="text-xs text-slate-500">Savol, taklif yoki muammo boʻlsa yozing.</p>
    </div>

    <form @submit.prevent="submit" class="space-y-2.5">
      <input v-model="form.mavzu" required minlength="3" maxlength="150" placeholder="Mavzu" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm" />
      <textarea v-model="form.xabar" required minlength="10" maxlength="3000" rows="4" placeholder="Xabaringiz (kamida 10 ta belgi)" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"></textarea>
      <button :disabled="sending" class="w-full sm:w-auto px-5 h-10 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-60">
        {{ sending ? 'Yuborilmoqda…' : 'Yuborish' }}
      </button>
    </form>

    <div v-if="items.length" class="space-y-2">
      <div v-for="m in items" :key="m.id" class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
        <div class="flex items-start justify-between gap-2">
          <p class="text-sm font-semibold break-words">{{ m.mavzu }}</p>
          <span class="shrink-0 text-[11px] text-slate-500">{{ holatLabel[m.holat] }}</span>
        </div>
        <p v-if="m.javob" class="mt-1.5 text-xs text-slate-700 dark:text-slate-300 whitespace-pre-wrap break-words"><b>Javob:</b> {{ m.javob }}</p>
      </div>
    </div>
  </section>
</template>
