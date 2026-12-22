<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getExerciseHistory, getExercises } from '../api'
import { store } from '../store'

const router = useRouter()

const loading = ref(true)
const error = ref('')
const exercises = ref([])
const history = ref([])
const activeTab = ref('list') // 'list' | 'history'
const typeFilter = ref('all')

const typeMeta = {
  quiz: { label: 'Variantli test', emoji: '⚡', color: 'bg-indigo-50 text-brand dark:bg-indigo-950/60 dark:text-indigo-300' },
  fill: { label: 'Boʻsh joyni toʻldirish', emoji: '✍️', color: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300' },
  order: { label: 'Soʻzlarni tartiblash', emoji: '🧩', color: 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300' },
  qa: { label: 'Savol-javob', emoji: '💬', color: 'bg-sky-50 text-sky-700 dark:bg-sky-950/60 dark:text-sky-300' },
  timed: { label: 'Vaqtli test', emoji: '⏱', color: 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300' },
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [exs, hist] = await Promise.all([getExercises(), getExerciseHistory()])
    exercises.value = exs
    history.value = hist
  } catch (e) {
    error.value = e.message || 'Mashqlarni yuklashda xatolik'
  } finally {
    loading.value = false
  }
}

onMounted(loadData)

const filtered = computed(() => {
  if (typeFilter.value === 'all') return exercises.value
  return exercises.value.filter(e => e.exercise_type === typeFilter.value)
})

function fmtDate(iso) {
  return new Date(iso).toLocaleString('uz-UZ', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Test va mashqlar</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Bilimingizni 5 xil interaktiv mashq turi orqali sinab koʻring va XP toʻplang
        </p>
      </div>
      <div class="flex items-center gap-2 bg-white dark:bg-slate-900 p-1 rounded-xl border border-slate-200 dark:border-slate-800 self-start">
        <button
          @click="activeTab = 'list'"
          class="px-4 py-2 rounded-lg text-xs font-semibold transition"
          :class="activeTab === 'list' ? 'bg-brand text-white' : 'text-slate-600 dark:text-slate-300'"
        >
          Mashqlar ({{ exercises.length }})
        </button>
        <button
          @click="activeTab = 'history'"
          class="px-4 py-2 rounded-lg text-xs font-semibold transition"
          :class="activeTab === 'history' ? 'bg-brand text-white' : 'text-slate-600 dark:text-slate-300'"
        >
          Test tarixi ({{ history.length }})
        </button>
      </div>
    </div>

    <!-- Seriya banneri -->
    <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3">
      <div>
        <p class="font-bold text-slate-900 dark:text-white">Sizning seriyangiz: {{ store.user?.streak_days || 0 }} kun 🔥</p>
        <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Har kuni test yoki dars bajarib XP va yutuqlarga ega boʻling</p>
      </div>
      <span class="px-3 py-1.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 text-xs font-bold">
        Jami XP: {{ store.user?.xp || 0 }}
      </span>
    </div>

    <div class="grid sm:grid-cols-2 gap-3">
      <button @click="router.push('/exercises/mistakes')" class="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/30 border border-rose-100 dark:border-rose-900 text-left hover:border-rose-300">
        <span class="text-sm font-bold text-rose-700 dark:text-rose-300">Xatolar ustida ishlash →</span>
        <span class="block text-xs text-rose-600/80 dark:text-rose-300/80 mt-1">Notoʻgʻri javoblarni qayta koʻrib chiqing</span>
      </button>
      <button @click="router.push('/career-path')" class="p-4 rounded-2xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900 text-left hover:border-indigo-300">
        <span class="text-sm font-bold text-brand dark:text-indigo-300">Yoʻnalish testi va oʻquv yoʻli →</span>
        <span class="block text-xs text-indigo-700/80 dark:text-indigo-300/80 mt-1">Qiziqishingizga mos kurslarni toping</span>
      </button>
    </div>

    <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <div v-for="n in 6" :key="n" class="h-44 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>
    </div>

    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 flex justify-between items-center">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadData" class="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold">Qayta yuklash</button>
    </div>

    <template v-else-if="activeTab === 'list'">
      <div class="flex gap-2 overflow-x-auto pb-1">
        <button
          @click="typeFilter = 'all'"
          class="shrink-0 px-3.5 h-9 rounded-full border text-xs font-semibold transition"
          :class="typeFilter === 'all' ? 'bg-brand border-brand text-white' : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'"
        >
          Barchasi
        </button>
        <button
          v-for="(meta, key) in typeMeta"
          :key="key"
          @click="typeFilter = key"
          class="shrink-0 px-3.5 h-9 rounded-full border text-xs font-semibold transition"
          :class="typeFilter === key ? 'bg-brand border-brand text-white' : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'"
        >
          {{ meta.emoji }} {{ meta.label }}
        </button>
      </div>

      <div v-if="!filtered.length" class="p-12 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-400">
        Bu turdagi mashqlar hozircha mavjud emas.
      </div>

      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="ex in filtered"
          :key="ex.id"
          class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand transition flex flex-col justify-between space-y-4"
        >
          <div>
            <div class="flex items-center justify-between gap-2">
              <span class="px-2.5 py-1 rounded-full text-[11px] font-semibold" :class="typeMeta[ex.exercise_type]?.color">
                {{ typeMeta[ex.exercise_type]?.emoji }} {{ ex.type_label }}
              </span>
              <span v-if="ex.best_percentage !== null" class="text-xs font-bold text-emerald-600">
                Eng yaxshi: {{ ex.best_percentage }}%
              </span>
            </div>

            <h2 class="font-bold text-slate-900 dark:text-white mt-3">{{ ex.title }}</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400 mt-1.5 line-clamp-2">{{ ex.description }}</p>
          </div>

          <div class="space-y-3">
            <div class="flex items-center justify-between text-xs text-slate-400">
              <span>❓ {{ ex.questions_count }} ta savol</span>
              <span v-if="ex.time_limit_seconds">⏱ {{ ex.time_limit_seconds }} soniya</span>
              <span v-else>⚡ +{{ ex.xp_per_correct }} XP/savol</span>
            </div>

            <button
              :disabled="!ex.questions_count"
              @click="router.push(`/exercises/${ex.id}`)"
              class="w-full h-10 rounded-xl bg-brand hover:bg-brand-dark text-white text-xs font-semibold transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ ex.questions_count ? ex.attempts_count > 0 ? 'Qayta ishlash →' : 'Boshlash →' : 'Savollar kiritilmagan' }}
            </button>
          </div>
        </div>
      </div>
    </template>

    <!-- Test tarixi -->
    <template v-else>
      <div v-if="!history.length" class="p-12 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-400">
        Siz hali birorta test ishlamagansiz.
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="h in history"
          :key="h.id"
          class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
        >
          <div>
            <div class="flex items-center gap-2">
              <span>{{ typeMeta[h.exercise_type]?.emoji || '📝' }}</span>
              <p class="font-bold text-slate-900 dark:text-white">{{ h.exercise_title }}</p>
            </div>
            <p class="text-xs text-slate-400 mt-1">
              {{ fmtDate(h.created_at) }} • ⏱ {{ h.duration_seconds }} soniya
              <span v-if="h.timed_out" class="text-rose-500 font-semibold">• Vaqt tugagan</span>
            </p>
          </div>

          <div class="flex items-center gap-3">
            <span class="px-3 py-1 rounded-full text-xs font-bold"
                  :class="h.percentage >= 80 ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300' : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'">
              {{ h.score }} / {{ h.total_questions }} ({{ h.percentage }}%)
            </span>
            <span class="text-xs font-bold text-brand">+{{ h.xp_earned }} XP</span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
