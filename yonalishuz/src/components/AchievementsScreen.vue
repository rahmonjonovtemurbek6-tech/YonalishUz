<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getAchievements } from '../api'
import Icon from './Icon.vue'

const router = useRouter()

const loading = ref(true)
const error = ref('')
const items = ref([])
const history = ref([])
const unlockedCount = ref(0)
const totalCount = ref(0)
const filter = ref('all') // 'all' | 'unlocked' | 'locked'

async function loadAchievements() {
  loading.value = true
  error.value = ''
  try {
    const res = await getAchievements()
    items.value = res.items || []
    history.value = res.history || []
    unlockedCount.value = res.unlocked_count || 0
    totalCount.value = res.total_count || 0
  } catch (e) {
    error.value = e.message || 'Yutuqlarni yuklashda xatolik'
  } finally {
    loading.value = false
  }
}

onMounted(loadAchievements)

const filtered = computed(() => {
  if (filter.value === 'unlocked') return items.value.filter(b => b.unlocked)
  if (filter.value === 'locked') return items.value.filter(b => !b.unlocked)
  return items.value
})

function fmtDate(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('uz-UZ', { day: '2-digit', month: 'short', year: 'numeric' })
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div class="flex items-center gap-3">
        <button @click="router.back()" class="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:text-brand">
          <Icon name="back" :size="18" />
        </button>
        <div>
          <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Yutuqlar va nishonlar</h1>
          <p class="text-xs text-slate-500 dark:text-slate-400">Ochilgan nishonlar: {{ unlockedCount }} / {{ totalCount }}</p>
        </div>
      </div>

      <div class="flex gap-1.5 bg-white dark:bg-slate-900 p-1 rounded-xl border border-slate-200 dark:border-slate-800 self-start">
        <button
          v-for="f in [
            { k: 'all', l: `Barchasi (${totalCount})` },
            { k: 'unlocked', l: `Olingan (${unlockedCount})` },
            { k: 'locked', l: 'Qolgan' },
          ]"
          :key="f.k"
          @click="filter = f.k"
          class="px-3 py-1.5 rounded-lg text-xs font-semibold transition"
          :class="filter === f.k ? 'bg-brand text-white' : 'text-slate-600 dark:text-slate-300'"
        >
          {{ f.l }}
        </button>
      </div>
    </div>

    <div v-if="loading" class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
      <div v-for="n in 8" :key="n" class="h-48 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>
    </div>

    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-sm text-red-600">
      {{ error }}
    </div>

    <template v-else>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="b in filtered"
          :key="b.id"
          class="p-5 rounded-2xl border transition flex flex-col items-center text-center"
          :class="b.unlocked
            ? 'bg-white dark:bg-slate-900 border-amber-200 dark:border-amber-900/60 shadow-xs'
            : 'bg-slate-50/80 dark:bg-slate-900/40 border-slate-200 dark:border-slate-800 opacity-85'"
        >
          <div
            class="w-16 h-16 rounded-full p-1 shadow-md"
            :class="b.unlocked
              ? 'bg-gradient-to-b from-amber-200 via-amber-400 to-amber-600'
              : 'bg-gradient-to-b from-slate-200 via-slate-300 to-slate-400 dark:from-slate-700 dark:to-slate-800'"
          >
            <div
              class="w-full h-full rounded-full flex items-center justify-center"
              :class="b.unlocked ? 'bg-gradient-to-b from-indigo-500 to-indigo-700 text-amber-300' : 'bg-slate-200 dark:bg-slate-800 text-slate-400'"
            >
              <Icon :name="b.unlocked ? (b.icon || 'trophy') : 'lock'" :size="26" />
            </div>
          </div>

          <h2 class="mt-3 font-bold text-slate-900 dark:text-white">{{ b.title }}</h2>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 flex-1">{{ b.description }}</p>

          <div class="w-full mt-4 space-y-1.5">
            <div class="flex justify-between text-[11px] text-slate-500 dark:text-slate-400">
              <span>{{ b.current_progress }} / {{ b.threshold }}</span>
              <span class="font-semibold text-brand">+{{ b.xp_bonus }} XP</span>
            </div>
            <div class="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
              <div
                class="h-full rounded-full transition-all"
                :class="b.unlocked ? 'bg-emerald-500' : 'bg-brand'"
                :style="{ width: Math.min(100, Math.round((b.current_progress / Math.max(1, b.threshold)) * 100)) + '%' }"
              ></div>
            </div>
          </div>

          <p v-if="b.unlocked" class="mt-2.5 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
            ✓ Olingan: {{ fmtDate(b.unlocked_at) }}
          </p>
        </div>
      </div>

      <!-- Yutuqlar tarixi -->
      <section class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3">
        <h2 class="font-bold text-slate-900 dark:text-white">Yutuqlar tarixi</h2>
        <div v-if="!history.length" class="text-xs text-slate-400 py-4 text-center">
          Hali birorta yutuq ochilmagan. Darslar va testlarni bajarishni boshlang!
        </div>
        <div v-else class="divide-y divide-slate-100 dark:divide-slate-800">
          <div v-for="h in history" :key="h.id" class="py-3 flex items-center justify-between gap-3">
            <div>
              <p class="text-sm font-semibold text-slate-900 dark:text-white">🏆 {{ h.title }}</p>
              <p class="text-xs text-slate-500 dark:text-slate-400">{{ h.description }}</p>
            </div>
            <div class="text-right shrink-0">
              <p class="text-xs font-bold text-emerald-600">+{{ h.xp_bonus }} XP</p>
              <p class="text-[11px] text-slate-400">{{ fmtDate(h.unlocked_at) }}</p>
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>
