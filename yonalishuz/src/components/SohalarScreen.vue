<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getSohalar, mediaUrl } from '../api'

const router = useRouter()

const q = ref('')
const filter = ref('Barchasi')
const filters = [
  { key: 'Barchasi', label: 'Barchasi' },
  { key: 'dev', label: 'Dasturlash' },
  { key: 'lang', label: 'Tillar' },
  { key: 'design', label: 'Dizayn' },
  { key: 'biz', label: 'Biznes' },
  { key: 'science', label: 'Fan va texnologiyalar' },
  { key: 'other', label: 'Boshqa sohalar' },
]

const fields = ref([])
const loading = ref(true)
const error = ref('')

async function loadFields() {
  loading.value = true
  error.value = ''
  try {
    fields.value = await getSohalar()
  } catch (err) {
    error.value = err.message || 'Maʼlumotlarni yuklashda xatolik yuz berdi'
  } finally {
    loading.value = false
  }
}

onMounted(loadFields)

const list = computed(() => {
  const query = q.value.trim().toLowerCase()
  return fields.value.filter(f => {
    const matchesGroup = filter.value === 'Barchasi' || f.field_code === filter.value
    const matchesSearch =
      !query ||
      (f.nomi || '').toLowerCase().includes(query) ||
      (f.tavsifi || '').toLowerCase().includes(query)
    return matchesGroup && matchesSearch
  })
})

function openField(f) {
  router.push({ path: '/courses', query: { field: f.field_code || f.id } })
}
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Taʼlim sohalari</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">Oʻzingizni qiziqtirgan yoʻnalishni tanlang va kurslarga yoziling</p>
      </div>
      <input
        v-model="q"
        placeholder="Soha qidirish…"
        class="w-full sm:w-72 h-11 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 outline-none focus:border-brand text-sm"
      />
    </div>

    <div class="flex gap-2 overflow-x-auto pb-1">
      <button
        v-for="f in filters"
        :key="f.key"
        @click="filter = f.key"
        class="shrink-0 px-4 h-9 rounded-full border text-sm font-medium transition"
        :class="filter === f.key
          ? 'bg-brand border-brand text-white shadow-sm'
          : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:border-brand'"
      >
        {{ f.label }}
      </button>
    </div>

    <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <div v-for="n in 6" :key="n" class="h-44 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>
    </div>

    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 flex items-center justify-between gap-4">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadFields" class="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold">Qayta yuklash</button>
    </div>

    <div v-else-if="!list.length" class="p-12 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-slate-400">
      Qidiruv boʻyicha soha topilmadi.
    </div>

    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <button
        v-for="f in list"
        :key="f.id"
        @click="openField(f)"
        class="group rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden text-left hover:border-brand hover:shadow-md transition flex flex-col"
      >
        <div class="relative h-32 w-full bg-gradient-to-br from-indigo-50 to-slate-100 dark:from-indigo-950/60 dark:to-slate-800 overflow-hidden">
          <img
            v-if="f.rasmi_url || f.rasmi"
            :src="mediaUrl(f.rasmi_url || f.rasmi)"
            :alt="f.nomi"
            class="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
          <div v-else class="w-full h-full flex items-center justify-center text-5xl">
            {{ f.emoji || '📚' }}
          </div>
          <span class="absolute top-3 right-3 px-2.5 py-1 rounded-full bg-white/90 dark:bg-slate-900/90 text-xs font-semibold text-slate-800 dark:text-slate-200 shadow-xs">
            {{ f.courses_count }} ta kurs
          </span>
        </div>

        <div class="p-4 flex-1 flex flex-col">
          <div class="flex items-center gap-2">
            <span class="text-xl">{{ f.emoji || '📚' }}</span>
            <h2 class="font-bold text-slate-900 dark:text-white group-hover:text-brand transition">{{ f.nomi }}</h2>
          </div>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-2 line-clamp-2 flex-1">
            {{ f.tavsifi || 'Ushbu sohada zamonaviy kurslar va amaliy darslar jamlangan.' }}
          </p>
          <p class="text-xs font-semibold text-brand mt-3">Kurslarni koʻrish →</p>
        </div>
      </button>
    </div>
  </div>
</template>
