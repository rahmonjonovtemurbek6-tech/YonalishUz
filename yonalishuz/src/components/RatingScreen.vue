<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getLeaderboard } from '../api'
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'

const router = useRouter()

const tabs = [
  { key: 'all', label: 'Umumiy' },
  { key: 'weekly', label: 'Haftalik' },
  { key: 'monthly', label: 'Oylik' },
]

const period = ref('all')
const q = ref('')
const loading = ref(true)
const error = ref('')
const topUsers = ref([])
const me = ref(null)
const totalUsers = ref(0)

async function loadLeaderboard() {
  loading.value = true
  error.value = ''
  try {
    const res = await getLeaderboard(period.value)
    topUsers.value = res.top_users || []
    me.value = res.me || null
    totalUsers.value = res.total_users || 0
  } catch (e) {
    error.value = e.message || 'Reytingni yuklashda xatolik'
  } finally {
    loading.value = false
  }
}

onMounted(loadLeaderboard)
watch(period, loadLeaderboard)

// Podium tartibi: 2-o'rin, 1-o'rin, 3-o'rin
const podium = computed(() => {
  const first = topUsers.value[0]
  const second = topUsers.value[1]
  const third = topUsers.value[2]
  const arr = []
  if (second) arr.push({ ...second, medal: '🥈', card: 'bg-slate-100 dark:bg-slate-800 border-slate-200 dark:border-slate-700 h-28', size: 58 })
  if (first) arr.push({ ...first, medal: '👑', card: 'bg-amber-50 dark:bg-amber-950/40 border-amber-300 dark:border-amber-700 h-36', size: 68 })
  if (third) arr.push({ ...third, medal: '🥉', card: 'bg-orange-50 dark:bg-orange-950/30 border-orange-200 dark:border-orange-800 h-28', size: 58 })
  return arr
})

const filteredUsers = computed(() => {
  const query = q.value.trim().toLowerCase()
  if (!query) return topUsers.value
  return topUsers.value.filter(u =>
    (u.name || '').toLowerCase().includes(query) ||
    (u.username || '').toLowerCase().includes(query)
  )
})

const hasAnyPeriodPoints = computed(() => topUsers.value.some(u => u.xp > 0))
const fmt = n => Number(n || 0).toLocaleString('en-US')

function rankBadgeClass(rank) {
  if (rank === 1) return 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300'
  if (rank === 2) return 'bg-slate-200 text-slate-800 dark:bg-slate-700 dark:text-slate-200'
  if (rank === 3) return 'bg-orange-100 text-orange-800 dark:bg-orange-950/70 dark:text-orange-300'
  return 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Reyting jadvali</h1>
        <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
          Jami {{ totalUsers }} ta faol foydalanuvchi XP boʻyicha saralangan
        </p>
      </div>

      <div class="flex items-center gap-2">
        <div class="grid grid-cols-3 p-1 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 sm:w-72">
          <button
            v-for="t in tabs"
            :key="t.key"
            @click="period = t.key"
            class="py-2 rounded-lg text-xs font-semibold transition"
            :class="period === t.key ? 'bg-brand text-white shadow-xs' : 'text-slate-600 dark:text-slate-300'"
          >
            {{ t.label }}
          </button>
        </div>

        <button
          @click="loadLeaderboard"
          class="px-3 h-10 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold hover:border-brand transition"
          title="Yangilash"
        >
          ↻
        </button>
      </div>
    </div>

    <div v-if="loading" class="h-72 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>

    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 flex items-center justify-between gap-3">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadLeaderboard" class="px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold">Qayta urinish</button>
    </div>

    <template v-else>
      <!-- Podium (Top 3) -->
      <div v-if="podium.length" class="grid grid-cols-3 gap-3 items-end max-w-2xl mx-auto pt-4">
        <div v-for="p in podium" :key="p.id" class="flex flex-col items-center">
          <span :class="p.rank === 1 ? 'text-3xl' : 'text-2xl'">{{ p.medal }}</span>
          <Avatar :name="p.name" :src="p.avatar" :size="p.size" class="-mb-7 z-10 relative" />
          <div class="w-full rounded-2xl border flex flex-col items-center justify-end pb-3 px-2 text-center" :class="p.card">
            <p class="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate max-w-full">
              {{ p.name }} <span v-if="p.is_me" class="text-brand">(Siz)</span>
            </p>
            <p class="text-[11px] font-bold text-brand dark:text-indigo-300 mt-0.5">{{ fmt(p.xp) }} ball</p>
            <p class="text-[10px] text-slate-400">{{ p.level }}-daraja</p>
          </div>
        </div>
      </div>

      <!-- Hali ball to'planmagan bo'lsa foydali yo'naltirish -->
      <div
        v-if="!hasAnyPeriodPoints"
        class="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
      >
        <p class="text-xs sm:text-sm text-amber-800 dark:text-amber-300">
          {{ period === 'all' ? 'Hali birorta foydalanuvchi ball toʻplamagan.' : 'Tanlangan davrda hali ball toʻplanmagan.' }}
          Darslarni tugatib yoki test ishlab ball (XP) toʻplashingiz mumkin!
        </p>
        <div class="flex gap-2 shrink-0">
          <button @click="router.push('/courses')" class="px-3.5 py-2 rounded-xl bg-brand text-white text-xs font-semibold">
            Kurslar
          </button>
          <button @click="router.push('/exercises')" class="px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold">
            Testlar
          </button>
        </div>
      </div>

      <!-- Sizning o'rningiz -->
      <div
        v-if="me"
        class="p-4 rounded-2xl bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-900 flex items-center gap-3.5"
      >
        <span class="px-3 py-1 rounded-lg bg-brand text-white text-xs font-bold">#{{ me.rank }}</span>
        <Avatar :name="me.name" :src="me.avatar" :size="42" />
        <div class="flex-1 min-w-0">
          <p class="text-sm font-bold text-slate-900 dark:text-white truncate">{{ me.name }} (Sizning oʻrningiz)</p>
          <p class="text-xs text-slate-500 dark:text-slate-400">
            {{ fmt(me.xp) }} ball • {{ me.level }}-daraja ({{ me.level_title }}) • {{ me.lessons_completed }} dars, {{ me.tests_completed }} test
          </p>
        </div>
        <span class="text-xs sm:text-sm font-bold text-orange-500 shrink-0">{{ me.streak_days }} kun 🔥</span>
      </div>

      <!-- To'liq reyting jadvali -->
      <div class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden">
        <div class="p-4 border-b border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 class="font-bold text-slate-900 dark:text-white">Toʻliq reyting jadvali</h2>
          <div class="relative w-full sm:w-64">
            <Icon name="search" :size="15" class="absolute left-3 top-3 text-slate-400" />
            <input
              v-model="q"
              placeholder="Oʻquvchi qidirish…"
              class="w-full h-9 pl-9 pr-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs outline-none focus:border-brand"
            />
          </div>
        </div>

        <div v-if="!filteredUsers.length" class="p-8 text-center text-sm text-slate-400">
          Reyting jadvalida foydalanuvchilar topilmadi.
        </div>

        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead class="bg-slate-50 dark:bg-slate-800/60 text-slate-500 dark:text-slate-400 text-xs">
              <tr>
                <th class="py-3 px-4">Oʻrin</th>
                <th class="py-3 px-4">Oʻquvchi</th>
                <th class="py-3 px-4">Daraja</th>
                <th class="py-3 px-4 hidden sm:table-cell">Faollik</th>
                <th class="py-3 px-4 hidden sm:table-cell">Seriya</th>
                <th class="py-3 px-4 text-right">Ball (XP)</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
              <tr
                v-for="u in filteredUsers"
                :key="u.id"
                :class="u.is_me ? 'bg-indigo-50/60 dark:bg-indigo-950/30 font-medium' : 'hover:bg-slate-50/60 dark:hover:bg-slate-800/30'"
              >
                <td class="py-3 px-4">
                  <span class="inline-flex items-center justify-center min-w-[32px] px-2 py-1 rounded-lg text-xs font-bold" :class="rankBadgeClass(u.rank)">
                    {{ u.rank === 1 ? '🥇' : u.rank === 2 ? '🥈' : u.rank === 3 ? '🥉' : '#' + u.rank }}
                  </span>
                </td>
                <td class="py-3 px-4">
                  <div class="flex items-center gap-3">
                    <Avatar :name="u.name" :src="u.avatar" :size="34" />
                    <div class="min-w-0">
                      <p class="font-semibold text-slate-900 dark:text-white truncate">
                        {{ u.name }}
                        <span v-if="u.is_me" class="ml-1 text-[11px] text-brand font-bold">(Siz)</span>
                      </p>
                      <p class="text-[11px] text-slate-400 truncate">@{{ u.username }}</p>
                    </div>
                  </div>
                </td>
                <td class="py-3 px-4 text-xs">
                  <span class="px-2.5 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 font-semibold">
                    {{ u.level }}-daraja
                  </span>
                </td>
                <td class="py-3 px-4 text-xs text-slate-500 dark:text-slate-400 hidden sm:table-cell">
                  {{ u.lessons_completed }} dars • {{ u.tests_completed }} test
                </td>
                <td class="py-3 px-4 text-xs font-semibold text-orange-500 hidden sm:table-cell">
                  {{ u.streak_days }} kun 🔥
                </td>
                <td class="py-3 px-4 text-right font-bold text-brand dark:text-indigo-400">
                  {{ fmt(u.xp) }} XP
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>
