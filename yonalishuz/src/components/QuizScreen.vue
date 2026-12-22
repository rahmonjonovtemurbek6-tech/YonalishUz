<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getExerciseDetail, submitExercise } from '../api'
import { refreshNotifications, setUser, showToast } from '../store'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const exercise = ref(null)
const currentIndex = ref(0)
const answers = reactive({})
const orderSelections = reactive({}) // { [qId]: [wordIndex, ...] }

const submitting = ref(false)
const result = ref(null)

const secondsLeft = ref(0)
const elapsedSeconds = ref(0)
let timer = null

async function loadExercise() {
  clearInterval(timer)
  loading.value = true
  error.value = ''
  result.value = null
  currentIndex.value = 0
  try {
    const data = await getExerciseDetail(route.params.id)
    exercise.value = data
    for (const q of data.questions || []) {
      answers[q.id] = ''
      orderSelections[q.id] = []
    }
    elapsedSeconds.value = 0
    if (data.exercise_type === 'timed' || data.time_limit_seconds > 0) {
      secondsLeft.value = data.time_limit_seconds || 90
    } else {
      secondsLeft.value = 0
    }
    startTimer()
  } catch (e) {
    error.value = e.message || 'Testni yuklashda xatolik yuz berdi'
  } finally {
    loading.value = false
  }
}

function startTimer() {
  clearInterval(timer)
  timer = setInterval(() => {
    if (result.value || !exercise.value) return
    elapsedSeconds.value++
    if (secondsLeft.value > 0) {
      secondsLeft.value--
      if (secondsLeft.value === 0) {
        clearInterval(timer)
        error.value = "Vaqt tugadi. Testni qaytadan boshlang. XP berilmadi."
      }
    }
  }, 1000)
}

onMounted(loadExercise)
onUnmounted(() => clearInterval(timer))

const questions = computed(() => exercise.value?.questions || [])
const cur = computed(() => questions.value[currentIndex.value])

function poolIndices(q) {
  const picked = orderSelections[q.id] || []
  return (q.options || []).map((_, idx) => idx).filter(idx => !picked.includes(idx))
}

function addOrderWord(q, wordIdx) {
  orderSelections[q.id].push(wordIdx)
  answers[q.id] = orderSelections[q.id].map(idx => q.options[idx]).join(' ')
}

function removeOrderWord(q, pos) {
  orderSelections[q.id].splice(pos, 1)
  answers[q.id] = orderSelections[q.id].map(idx => q.options[idx]).join(' ')
}

const hasCurrentAnswer = computed(() => {
  if (!cur.value) return false
  const val = answers[cur.value.id]
  return String(val ?? '').trim().length > 0
})

async function submitAll(timedOut = false) {
  if (submitting.value || !exercise.value || error.value) return
  submitting.value = true
  clearInterval(timer)
  try {
    const res = await submitExercise(exercise.value.id, {
      answers: { ...answers },
      duration_seconds: elapsedSeconds.value,
      timed_out: timedOut,
    })
    result.value = res
    if (res.user) setUser(res.user)
    await refreshNotifications()
    if (res.xp_earned > 0) {
      showToast(`Test yakunlandi! +${res.xp_earned} XP`)
    }
  } catch (e) {
    showToast(e.message, 'error')
    startTimer()
  } finally {
    submitting.value = false
  }
}

function nextOrSubmit() {
  if (currentIndex.value < questions.value.length - 1) {
    currentIndex.value++
  } else {
    submitAll(false)
  }
}

function fmtClock(sec) {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}
</script>

<template>
  <div class="max-w-3xl mx-auto space-y-5">
    <div class="flex items-center justify-between">
      <button @click="router.push('/exercises')" class="inline-flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-brand">
        <Icon name="back" :size="18" /> Mashqlarga qaytish
      </button>

      <div v-if="secondsLeft > 0 && !result" class="px-3 py-1.5 rounded-full bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-300 text-xs font-bold">
        ⏱ {{ fmtClock(secondsLeft) }}
      </div>
    </div>

    <div v-if="loading" class="h-72 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>

    <div v-else-if="error" class="p-6 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-600 dark:text-red-300">
      {{ error }}
      <button @click="loadExercise" class="block mt-4 px-4 py-2 rounded-xl bg-brand text-white">Qayta boshlash</button>
    </div>

    <div v-else-if="exercise && !questions.length" class="p-6 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-700 dark:text-amber-300">
      <p class="font-semibold">Bu testga hali savol qoʻshilmagan.</p>
      <p class="text-sm mt-1">Administrator savollarni kiritgandan keyin testni ishlashingiz mumkin.</p>
      <button @click="router.push('/exercises')" class="mt-4 px-4 py-2 rounded-xl bg-brand text-white text-sm font-semibold">Testlar roʻyxatiga qaytish</button>
    </div>

    <!-- NATIJA EKRANI -->
    <div v-else-if="result" class="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 sm:p-8 space-y-6">
      <div class="text-center space-y-2">
        <div class="text-5xl">{{ result.percentage >= 80 ? '🏆' : result.percentage >= 50 ? '👍' : '💪' }}</div>
        <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
          {{ result.score }} / {{ result.total_questions }} toʻgʻri ({{ result.percentage }}%)
        </h1>
        <p class="text-sm text-slate-500 dark:text-slate-400">
          Sarflangan vaqt: {{ result.duration_seconds }} soniya
          <span v-if="result.timed_out" class="text-rose-500 font-semibold">• Vaqt tugadi</span>
        </p>
        <div
          class="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-bold"
          :class="result.passed ? 'bg-emerald-500 text-white' : 'bg-rose-100 dark:bg-rose-950/50 text-rose-700 dark:text-rose-300'"
        >
          {{ result.passed
            ? result.xp_blocked_by_video
              ? '🏆 Barcha savollar toʻgʻri! Video va dars shartlari tugagach XP beriladi'
              : `🏆 Barcha savollar toʻgʻri! +${result.xp_earned} XP`
            : '❌ Test toʻliq bajarilmadi — XP berilmadi'
          }}
        </div>
        <div v-if="result.unlocked_achievements?.length" class="text-xs font-semibold text-brand dark:text-indigo-300 pt-1">
          Yangi yutuqlar: {{ result.unlocked_achievements.map(a => a.title).join(', ') }}
        </div>
      </div>

      <!-- Har bir savolning batafsil tahlili va tushuntirishi -->
      <div class="space-y-3">
        <h2 class="font-bold text-slate-900 dark:text-white">Javoblar tahlili va tushuntirish</h2>
        <div
          v-for="(item, idx) in result.results"
          :key="item.question_id"
          class="p-4 rounded-2xl border space-y-1.5"
          :class="item.is_correct
            ? 'bg-emerald-50/60 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-900'
            : 'bg-rose-50/60 dark:bg-rose-950/20 border-rose-200 dark:border-rose-900'"
        >
          <div class="flex items-start justify-between gap-3">
            <p class="text-sm font-semibold text-slate-900 dark:text-white">{{ idx + 1 }}. {{ item.prompt }}</p>
            <span class="text-xs font-bold shrink-0" :class="item.is_correct ? 'text-emerald-600' : 'text-rose-600'">
              {{ item.is_correct ? '✓ Toʻgʻri' : '✕ Notoʻgʻri' }}
            </span>
          </div>
          <p class="text-xs text-slate-600 dark:text-slate-300">
            Sizning javobingiz: <b>{{ item.user_answer || '(Javob berilmadi)' }}</b>
          </p>
          <p v-if="!item.is_correct" class="text-xs text-emerald-700 dark:text-emerald-300">
            Toʻgʻri javob: <b>{{ item.correct_answer }}</b>
          </p>
          <p class="text-xs text-slate-500 dark:text-slate-400 bg-white/70 dark:bg-slate-800/70 p-2.5 rounded-xl mt-1">
            💡 {{ item.explanation }}
          </p>
        </div>
      </div>

      <div class="flex flex-col sm:flex-row gap-3">
        <button @click="loadExercise" class="flex-1 h-12 rounded-xl bg-brand hover:bg-brand-dark text-white font-semibold text-sm transition">
          Qayta urinish
        </button>
        <button @click="router.push('/exercises')" class="flex-1 h-12 rounded-xl border border-slate-200 dark:border-slate-700 font-semibold text-sm hover:bg-slate-50 dark:hover:bg-slate-800 transition">
          Mashqlarga qaytish
        </button>
      </div>
    </div>

    <!-- SAVOL OYNASI -->
    <div v-else-if="exercise && cur" class="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 sm:p-8 space-y-6">
      <div>
        <div class="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span class="font-semibold text-brand">{{ exercise.title }}</span>
          <span>{{ currentIndex + 1 }} / {{ questions.length }}</span>
        </div>
        <div class="mt-2 h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
          <div class="h-full bg-brand rounded-full transition-all" :style="{ width: ((currentIndex + 1) / questions.length) * 100 + '%' }"></div>
        </div>
      </div>

      <div class="p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
        <h2 class="text-lg sm:text-xl font-bold text-slate-900 dark:text-white">{{ cur.prompt }}</h2>
        <p v-if="cur.hint" class="text-xs text-slate-500 dark:text-slate-400 mt-1.5">Izoh: {{ cur.hint }}</p>
      </div>

      <!-- 1. Variantli test -->
      <div v-if="cur.question_type === 'quiz'" class="quiz-options space-y-2.5">
        <button
          v-for="(opt, idx) in cur.options"
          :key="idx"
          @click="answers[cur.id] = String(idx)"
          class="w-full p-4 rounded-2xl border text-left text-sm font-medium flex items-center gap-3 transition"
          :class="String(answers[cur.id]) === String(idx)
            ? 'border-brand bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-200'
            : 'border-slate-200 dark:border-slate-700 hover:border-brand/60'"
        >
          <span class="w-7 h-7 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center justify-center text-xs font-bold shrink-0">
            {{ 'ABCDEF'[idx] || idx + 1 }}
          </span>
          <span>{{ opt }}</span>
        </button>
      </div>

      <!-- 2. Bo'sh joyni to'ldirish -->
      <div v-else-if="cur.question_type === 'fill'" class="space-y-4">
        <div v-if="cur.options?.length" class="grid grid-cols-2 gap-2.5">
          <button
            v-for="opt in cur.options"
            :key="opt"
            @click="answers[cur.id] = opt"
            class="p-3.5 rounded-xl border text-sm font-medium transition"
            :class="answers[cur.id] === opt
              ? 'border-brand bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-200'
              : 'border-slate-200 dark:border-slate-700 hover:border-brand/60'"
          >
            {{ opt }}
          </button>
        </div>
        <input
          v-model="answers[cur.id]"
          type="text"
          placeholder="Boʻsh joy uchun javobni yozing…"
          class="w-full h-12 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm outline-none focus:border-brand"
        />
      </div>

      <!-- 3. So'zlarni to'g'ri tartiblash -->
      <div v-else-if="cur.question_type === 'order'" class="space-y-4">
        <div class="min-h-24 p-4 rounded-2xl border-2 border-dashed border-slate-200 dark:border-slate-700 flex flex-wrap gap-2 content-start">
          <button
            v-for="(wordIdx, pos) in orderSelections[cur.id]"
            :key="`${wordIdx}-${pos}`"
            @click="removeOrderWord(cur, pos)"
            class="px-3.5 py-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 border border-brand text-brand dark:text-indigo-200 text-sm font-medium"
          >
            {{ cur.options[wordIdx] }}
          </button>
          <span v-if="!orderSelections[cur.id]?.length" class="text-xs text-slate-400 self-center">
            Gap tuzish uchun quyidagi soʻzlarni tartib bilan bosing
          </span>
        </div>

        <div class="flex flex-wrap gap-2">
          <button
            v-for="wordIdx in poolIndices(cur)"
            :key="wordIdx"
            @click="addOrderWord(cur, wordIdx)"
            class="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm font-medium hover:border-brand transition"
          >
            {{ cur.options[wordIdx] }}
          </button>
        </div>
      </div>

      <!-- 4. Savol-javob -->
      <div v-else class="space-y-2">
        <textarea
          v-model="answers[cur.id]"
          rows="4"
          placeholder="Javobingizni batafsil yoki qisqacha yozing…"
          class="w-full p-4 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm outline-none focus:border-brand"
        ></textarea>
      </div>

      <!-- Navigatsiya -->
      <div class="flex items-center justify-between gap-3 pt-2">
        <button
          :disabled="currentIndex === 0"
          @click="currentIndex--"
          class="px-5 h-11 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-medium disabled:opacity-40"
        >
          ← Oldingi
        </button>

        <button
          @click="nextOrSubmit"
          :disabled="!hasCurrentAnswer || submitting"
          class="px-6 h-11 rounded-xl bg-brand hover:bg-brand-dark disabled:opacity-40 text-white text-sm font-semibold transition"
        >
          {{ submitting ? 'Tekshirilmoqda...' : currentIndex === questions.length - 1 ? 'Testni yakunlash ✓' : 'Keyingi savol →' }}
        </button>
      </div>
    </div>
  </div>
</template>
