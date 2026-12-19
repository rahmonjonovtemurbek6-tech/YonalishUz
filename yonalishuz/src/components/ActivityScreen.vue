<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  createScheduleItem,
  deleteScheduleItem,
  getActivity,
  getKurslar,
  getSchedule,
  logStudyTime,
  updateScheduleItem,
} from '../api'
import { setUser, showToast } from '../store'
import Icon from './Icon.vue'

const loading = ref(true)
const error = ref('')
const data = ref(null)
const schedule = ref([])
const courses = ref([])

const newTask = reactive({
  day_of_week: (new Date().getDay() + 6) % 7,
  title: '',
  kurs: '',
  start_time: '19:00',
  duration_minutes: 30,
})
const addingTask = ref(false)
const loggingTime = ref(false)

const daysUz = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba']

const todayText = computed(() => {
  const months = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr']
  const d = new Date()
  return `Bugun, ${d.getDate()}-${months[d.getMonth()]}`
})

async function loadAll() {
  loading.value = true
  error.value = ''
  try {
    const [act, sch, crs] = await Promise.all([getActivity(), getSchedule(), getKurslar()])
    data.value = act
    schedule.value = sch
    courses.value = crs
  } catch (e) {
    error.value = e.message || 'Statistikani yuklashda xatolik'
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)

const radius = 38
const circ = 2 * Math.PI * radius
const progressPct = computed(() => data.value?.today?.progress_percent ?? 0)
const dashOffset = computed(() => circ - (progressPct.value / 100) * circ)

const maxMonthlyMin = computed(() => {
  const weeks = data.value?.monthly?.weeks || []
  return Math.max(30, ...weeks.map(w => w.minutes))
})

async function quickLogMinutes(mins) {
  if (loggingTime.value) return
  loggingTime.value = true
  try {
    const res = await logStudyTime(mins)
    if (res.user) setUser(res.user)
    showToast(`+${mins} daqiqa oʻqish vaqti qayd etildi!`)
    await loadAll()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    loggingTime.value = false
  }
}

async function addSchedule() {
  if (!newTask.title.trim()) return
  addingTask.value = true
  try {
    const item = await createScheduleItem({
      day_of_week: Number(newTask.day_of_week),
      title: newTask.title.trim(),
      kurs: newTask.kurs ? Number(newTask.kurs) : null,
      start_time: newTask.start_time,
      duration_minutes: Number(newTask.duration_minutes) || 30,
    })
    schedule.value.push(item)
    newTask.title = ''
    showToast('Oʻqish jadvaliga qoʻshildi')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    addingTask.value = false
  }
}

async function toggleDoneToday(item) {
  try {
    const updated = await updateScheduleItem(item.id, { toggle_today: true })
    Object.assign(item, updated)
    await loadAll()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function removeSchedule(id) {
  try {
    await deleteScheduleItem(id)
    schedule.value = schedule.value.filter(s => s.id !== id)
    showToast('Jadvaldan oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Faollik va statistika</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">{{ todayText }}</p>
      </div>
      <div class="flex items-center gap-2">
        <button
          @click="quickLogMinutes(10)"
          :disabled="loggingTime"
          class="px-3.5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-semibold transition"
        >
          +10 daqiqa mustaqil oʻqish
        </button>
      </div>
    </div>

    <div v-if="loading" class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div v-for="n in 4" :key="n" class="h-44 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>
    </div>

    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 flex justify-between items-center">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadAll" class="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold">Qayta urinish</button>
    </div>

    <template v-else-if="data">
      <!-- Umumiy kartochkalar -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <p class="text-xs text-slate-500 dark:text-slate-400">Ketma-ket kunlar</p>
          <p class="text-2xl font-bold mt-1 text-orange-500">{{ data.totals.streak_days }} kun 🔥</p>
          <p class="text-[11px] text-slate-400 mt-0.5">Rekord: {{ data.totals.longest_streak }} kun</p>
        </div>
        <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <p class="text-xs text-slate-500 dark:text-slate-400">Toʻplangan XP</p>
          <p class="text-2xl font-bold mt-1 text-brand dark:text-indigo-400">{{ data.totals.total_xp }} XP</p>
          <p class="text-[11px] text-slate-400 mt-0.5">{{ data.totals.level }}-daraja ({{ data.totals.level_title }})</p>
        </div>
        <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <p class="text-xs text-slate-500 dark:text-slate-400">Tugatilgan darslar</p>
          <p class="text-2xl font-bold mt-1 text-emerald-600 dark:text-emerald-400">{{ data.totals.total_lessons_completed }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">Bugun: {{ data.today.lessons_completed }} ta</p>
        </div>
        <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <p class="text-xs text-slate-500 dark:text-slate-400">Ishlangan testlar</p>
          <p class="text-2xl font-bold mt-1 text-slate-900 dark:text-white">{{ data.totals.total_tests_completed }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">Bugun: {{ data.today.tests_completed }} ta</p>
        </div>
      </div>

      <!-- Kunlik maqsad + Haftalik faollik -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <!-- Kunlik maqsad -->
        <div class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div class="flex items-center justify-between mb-4">
            <h2 class="font-bold text-slate-900 dark:text-white">Bugungi kunlik maqsad</h2>
            <span v-if="data.today.goal_bonus_awarded" class="px-2.5 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 text-xs font-semibold">
              +30 XP bonus olindi 🎉
            </span>
          </div>

          <div class="flex items-center gap-6">
            <div class="relative w-24 h-24 shrink-0 flex items-center justify-center">
              <svg viewBox="0 0 92 92" class="w-full h-full -rotate-90">
                <circle cx="46" cy="46" :r="radius" stroke="currentColor" class="text-slate-200 dark:text-slate-800" stroke-width="9" fill="none" />
                <circle
                  cx="46"
                  cy="46"
                  :r="radius"
                  stroke="#10b981"
                  stroke-width="9"
                  fill="none"
                  stroke-linecap="round"
                  :stroke-dasharray="circ"
                  :stroke-dashoffset="dashOffset"
                  class="transition-all duration-500"
                />
              </svg>
              <span class="absolute text-lg font-bold text-slate-900 dark:text-white">{{ progressPct }}%</span>
            </div>

            <div class="space-y-1">
              <p class="text-xs text-slate-500 dark:text-slate-400">Bugungi oʻqish vaqti:</p>
              <p class="text-2xl font-bold text-slate-900 dark:text-white">
                {{ data.today.minutes_studied }} / {{ data.today.daily_goal_minutes }} daqiqa
              </p>
              <p class="text-xs text-slate-500 dark:text-slate-400">
                <span v-if="data.today.remaining_minutes > 0">Maqsadga yetish uchun yana {{ data.today.remaining_minutes }} daqiqa qoldi ✨</span>
                <span v-else class="text-emerald-600 font-semibold">Bugungi maqsad toʻliq bajarildi! 🎉</span>
              </p>
              <p class="text-xs text-brand dark:text-indigo-400 font-medium pt-1">
                Bugun toʻplangan: +{{ data.today.xp_earned }} XP
              </p>
            </div>
          </div>
        </div>

        <!-- Haftalik faollik -->
        <div class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div class="flex items-center justify-between mb-4">
            <h2 class="font-bold text-slate-900 dark:text-white">Haftalik statistika</h2>
            <span class="text-xs text-slate-500 dark:text-slate-400">
              Jami: <b class="text-slate-900 dark:text-white">{{ data.weekly_total_hours }} soat</b> ({{ data.weekly_xp }} XP)
            </span>
          </div>

          <div class="overflow-x-auto">
          <div class="grid grid-cols-7 gap-2 items-end h-32 pt-2 min-w-[560px]">
            <div v-for="w in data.weekly" :key="w.date" class="flex flex-col items-center h-full justify-end gap-1.5">
              <span class="text-[10px] text-slate-400">{{ w.minutes }}m</span>
              <div class="w-5 sm:w-7 h-20 rounded-lg bg-slate-100 dark:bg-slate-800 flex items-end overflow-hidden">
                <div
                  class="w-full rounded-lg transition-all duration-500"
                  :class="w.is_today ? 'bg-emerald-500' : 'bg-brand'"
                  :style="{ height: Math.max(w.minutes > 0 ? 12 : 0, w.percent) + '%' }"
                ></div>
              </div>
              </div>
              <span class="text-[11px] font-medium" :class="w.is_today ? 'text-emerald-600 font-bold' : 'text-slate-500 dark:text-slate-400'">
                {{ w.label }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Oylik statistika -->
      <div class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-bold text-slate-900 dark:text-white">Oylik statistika (oxirgi 30 kun)</h2>
          <div class="flex flex-wrap gap-3 text-xs text-slate-500 dark:text-slate-400">
            <span>⏱ <b>{{ data.monthly.total_minutes }}</b> daqiqa</span>
            <span>📚 <b>{{ data.monthly.total_lessons }}</b> dars</span>
            <span>📝 <b>{{ data.monthly.total_tests }}</b> test</span>
            <span>⚡ <b>{{ data.monthly.total_xp }}</b> XP</span>
          </div>
        </div>

        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div v-for="wk in data.monthly.weeks" :key="wk.label" class="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
            <div class="flex justify-between text-xs">
              <span class="font-semibold text-slate-700 dark:text-slate-200">{{ wk.label }}</span>
              <span class="text-slate-400">{{ wk.minutes }} daq</span>
            </div>
            <div class="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
              <div class="h-full bg-indigo-500 rounded-full" :style="{ width: Math.round((wk.minutes / maxMonthlyMin) * 100) + '%' }"></div>
            </div>
            <p class="text-[11px] text-brand dark:text-indigo-400 font-medium">+{{ wk.xp }} XP</p>
          </div>
        </div>
      </div>

      <!-- O'qish jadvali -->
      <div class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
        <h2 class="font-bold text-slate-900 dark:text-white">Oʻqish jadvali va rejalar</h2>

        <form @submit.prevent="addSchedule" class="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
          <select v-model="newTask.day_of_week" class="h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs">
            <option v-for="(d, idx) in daysUz" :key="idx" :value="idx">{{ d }}</option>
          </select>
          <input
            v-model="newTask.title"
            required
            placeholder="Reja nomi (masalan: Python 2-dars)"
            class="sm:col-span-2 h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs outline-none focus:border-brand"
          />
          <div class="flex gap-2">
            <input v-model="newTask.start_time" type="time" class="flex-1 h-10 px-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs" />
            <input v-model="newTask.duration_minutes" type="number" min="5" max="240" class="w-16 h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs" />
          </div>
          <button :disabled="addingTask" class="h-10 rounded-xl bg-brand hover:bg-brand-dark text-white text-xs font-semibold transition">
            + Qoʻshish
          </button>
        </form>

        <div v-if="!schedule.length" class="text-center py-6 text-xs text-slate-400">
          Hali oʻqish jadvali tuzilmagan. Yuqoridan yangi dars vaqtini qoʻshing.
        </div>

        <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
          <div
            v-for="item in schedule"
            :key="item.id"
            class="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 flex items-center justify-between gap-3"
          >
            <button @click="toggleDoneToday(item)" class="flex items-center gap-3 text-left flex-1 min-w-0">
              <span
                class="w-5 h-5 rounded-md border flex items-center justify-center shrink-0"
                :class="item.completed_today ? 'bg-emerald-500 border-emerald-500 text-white' : 'border-slate-300 dark:border-slate-600'"
              >
                <Icon v-if="item.completed_today" name="check" :size="12" :stroke="3" />
              </span>
              <div class="min-w-0">
                <p class="text-sm font-semibold text-slate-900 dark:text-white truncate" :class="item.completed_today && 'line-through opacity-60'">
                  {{ item.title }}
                </p>
                <p class="text-[11px] text-slate-400">
                  {{ item.day_label }} • {{ item.start_time?.slice(0, 5) }} • {{ item.duration_minutes }} daqiqa
                </p>
              </div>
            </button>

            <button @click="removeSchedule(item.id)" class="p-1.5 text-slate-400 hover:text-red-500 transition" aria-label="O'chirish">
              <Icon name="trash" :size="16" />
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
