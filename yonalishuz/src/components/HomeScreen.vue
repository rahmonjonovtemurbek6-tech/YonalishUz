<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getActivity, getKurslar, getSchedule, getSohalar, mediaUrl } from '../api'
import { store } from '../store'
import Icon from './Icon.vue'
import Avatar from './Avatar.vue'

const router = useRouter()

const loading = ref(true)
const error = ref('')
const activity = ref(null)
const fields = ref([])
const courses = ref([])
const schedule = ref([])

async function loadHome() {
  loading.value = true
  error.value = ''
  try {
    const [act, flds, crss, sch] = await Promise.all([
      getActivity(),
      getSohalar(),
      getKurslar(),
      getSchedule(),
    ])
    activity.value = act
    fields.value = flds
    courses.value = crss
    schedule.value = sch
  } catch (e) {
    error.value = e.message || 'Maʼlumotlarni yuklashda xatolik yuz berdi'
  } finally {
    loading.value = false
  }
}

onMounted(loadHome)

const enrolledCourses = computed(() => courses.value.filter(c => c.is_enrolled))
const featuredCourses = computed(() => {
  const notEnrolled = courses.value.filter(c => !c.is_enrolled)
  return (notEnrolled.length ? notEnrolled : courses.value).slice(0, 4)
})

const todayWeekday = (new Date().getDay() + 6) % 7
const todaySchedule = computed(() => schedule.value.filter(s => s.day_of_week === todayWeekday))

const goalPercent = computed(() => activity.value?.today?.progress_percent ?? 0)
const radius = 34
const circ = 2 * Math.PI * radius
const dashOffset = computed(() => circ - (goalPercent.value / 100) * circ)
</script>

<template>
  <div class="home-page space-y-5 sm:space-y-6">
    <header class="mobile-home-header md:hidden">
      <div class="flex items-center gap-3">
        <Avatar :name="store.user?.name" :src="store.user?.avatar" :size="42" />
        <div class="min-w-0">
          <p class="text-[11px] text-slate-500 dark:text-slate-400">Xush kelibsiz</p>
          <p class="text-sm font-bold text-slate-900 dark:text-white truncate">
            Salom, {{ store.user?.first_name || store.user?.name || 'Oʻquvchi' }}! 👋
          </p>
        </div>
      </div>
      <div class="flex items-center gap-2">
        <button
          @click="router.push('/activity')"
          class="mobile-header-icon"
          aria-label="Faollik"
        >
          <Icon name="activity" :size="18" />
        </button>
        <button
          @click="router.push('/profile')"
          class="mobile-header-icon"
          aria-label="Profil sozlamalari"
        >
          <Icon name="settings" :size="18" />
        </button>
      </div>
    </header>

    <button
      @click="router.push('/courses')"
      class="mobile-search md:hidden"
    >
      <Icon name="search" :size="17" />
      <span>Qidirish…</span>
      <span class="mobile-search-filter">
        <Icon name="grid" :size="16" />
      </span>
    </button>

    <section class="mobile-hero md:hidden">
      <div class="relative z-10">
        <p class="mobile-hero-eyebrow">Oʻquv sayohatingiz</p>
        <h1>Oʻz kelajagingizni bugun quring</h1>
        <p>Qiziqishlaringizni kashf eting, yangi bilimlarni egallang va maqsadlaringiz sari dadil qadam tashlang.</p>
        <button @click="router.push('/courses')" class="mobile-hero-button">
          Boshlash
          <span>→</span>
        </button>
      </div>
      <div class="mobile-hero-art" aria-hidden="true">
        <span class="mobile-hero-ring ring-one"></span>
        <span class="mobile-hero-ring ring-two"></span>
        <span class="mobile-hero-code">&lt;/&gt;</span>
      </div>
    </section>

    <!-- Xush kelibsiz banneri -->
    <section class="desktop-welcome rounded-3xl bg-gradient-to-br from-indigo-600 via-indigo-600 to-violet-700 text-white p-6 sm:p-8 shadow-lg shadow-indigo-500/20">
      <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
        <div class="space-y-2 max-w-xl">
          <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-xs font-semibold">
            {{ store.user?.level || 1 }}-daraja • {{ store.user?.level_title || 'Yangi boshlovchi' }}
          </span>
          <h1 class="text-2xl sm:text-3xl font-bold tracking-tight">
            Salom, {{ store.user?.first_name || store.user?.name || 'Oʻquvchi' }}! 👋
          </h1>
          <p class="text-sm text-indigo-100 leading-relaxed">
            Bugungi bilimingizni oshirishga tayyormisiz? Kurslarni davom ettiring, mashqlar bajaring va yangi yutuqlarga erishing.
          </p>
          <div class="flex flex-wrap gap-3 pt-2">
            <button
              @click="router.push('/courses')"
              class="px-4 py-2.5 rounded-xl bg-white text-indigo-700 font-semibold text-sm hover:bg-indigo-50 transition"
            >
              Kurslarni koʻrish
            </button>
            <button
              @click="router.push('/exercises')"
              class="px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white font-semibold text-sm transition"
            >
              Mashq bajarish ⚡
            </button>
            <button
              @click="router.push('/rating')"
              class="px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white font-semibold text-sm transition"
            >
              Reyting 🏆
            </button>
          </div>
        </div>

        <!-- Kunlik maqsad mini-karta -->
        <button
          @click="router.push('/activity')"
          class="bg-white/10 backdrop-blur-sm border border-white/20 rounded-2xl p-4 flex items-center gap-4 text-left hover:bg-white/15 transition shrink-0"
        >
          <div class="relative w-20 h-20 flex items-center justify-center shrink-0">
            <svg class="w-full h-full -rotate-90" viewBox="0 0 80 80">
              <circle cx="40" cy="40" :r="radius" stroke="rgba(255,255,255,0.2)" stroke-width="7" fill="none" />
              <circle
                cx="40"
                cy="40"
                :r="radius"
                stroke="#34d399"
                stroke-width="7"
                stroke-linecap="round"
                fill="none"
                :stroke-dasharray="circ"
                :stroke-dashoffset="dashOffset"
                class="transition-all duration-500"
              />
            </svg>
            <span class="absolute text-base font-bold">{{ goalPercent }}%</span>
          </div>
          <div>
            <p class="text-xs text-indigo-100">Kunlik maqsad</p>
            <p class="text-lg font-bold">
              {{ activity?.today?.minutes_studied ?? 0 }} / {{ activity?.today?.daily_goal_minutes ?? store.user?.daily_goal_minutes ?? 30 }} daq
            </p>
            <p class="text-xs text-emerald-300 mt-0.5">
              🔥 {{ store.user?.streak_days || 0 }} kunlik seriya
            </p>
          </div>
        </button>
      </div>
    </section>

    <!-- Yuklanish yoki xatolik -->
    <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div v-for="n in 4" :key="n" class="h-28 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>
    </div>

    <div v-else-if="error" class="p-4 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 flex items-center justify-between gap-4">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadHome" class="px-3.5 py-2 rounded-xl bg-red-600 text-white text-xs font-semibold">Qayta urinish</button>
    </div>

    <template v-else>
      <!-- Tezkor statistika -->
      <section class="mobile-home-stats grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <button @click="router.push('/activity')" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-left hover:border-brand transition">
          <p class="text-xs text-slate-500 dark:text-slate-400">Umumiy XP</p>
          <p class="text-2xl font-bold mt-1 text-brand dark:text-indigo-400">{{ activity?.totals?.total_xp ?? 0 }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">Bugun +{{ activity?.today?.xp_earned ?? 0 }} XP</p>
        </button>

        <button @click="router.push('/courses?enrolled=1')" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-left hover:border-brand transition">
          <p class="text-xs text-slate-500 dark:text-slate-400">Tugatilgan darslar</p>
          <p class="text-2xl font-bold mt-1 text-emerald-600 dark:text-emerald-400">{{ activity?.totals?.total_lessons_completed ?? 0 }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">{{ activity?.totals?.enrolled_courses_count ?? 0 }} ta kursga yozilgan</p>
        </button>

        <button @click="router.push('/exercises')" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-left hover:border-brand transition">
          <p class="text-xs text-slate-500 dark:text-slate-400">Ishlangan testlar</p>
          <p class="text-2xl font-bold mt-1 text-slate-900 dark:text-white">{{ activity?.totals?.total_tests_completed ?? 0 }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">5 xil mashq turi</p>
        </button>

        <button @click="router.push('/achievements')" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-left hover:border-brand transition">
          <p class="text-xs text-slate-500 dark:text-slate-400">Sertifikatlar</p>
          <p class="text-2xl font-bold mt-1 text-amber-500">{{ activity?.totals?.certificates_count ?? 0 }}</p>
          <p class="text-[11px] text-slate-400 mt-0.5">Yutuqlarni koʻrish →</p>
        </button>
      </section>

      <!-- Davom ettirilayotgan kurslar -->
      <section v-if="enrolledCourses.length" class="space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="text-lg font-bold text-slate-900 dark:text-white">Oʻqishni davom ettirish</h2>
          <button @click="router.push('/courses?enrolled=1')" class="text-xs font-semibold text-brand hover:underline">Barchasi →</button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            v-for="c in enrolledCourses.slice(0, 4)"
            :key="c.id"
            class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row gap-4 items-start sm:items-center"
          >
            <img
              v-if="c.rasmi_url || c.rasmi"
              :src="mediaUrl(c.rasmi_url || c.rasmi)"
              :alt="c.nomi"
              class="w-full sm:w-24 h-32 sm:h-20 rounded-xl object-cover shrink-0 bg-slate-100"
            />
            <div v-else class="w-full sm:w-24 h-20 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 flex items-center justify-center text-2xl shrink-0">
              🎓
            </div>

            <div class="flex-1 min-w-0 w-full">
              <p class="text-[11px] font-medium text-brand dark:text-indigo-400">{{ c.soha_nomi }}</p>
              <h3 class="font-bold text-slate-900 dark:text-white truncate">{{ c.nomi }}</h3>
              <div class="flex items-center gap-2.5 mt-2">
                <div class="flex-1 h-2 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                  <div class="h-full rounded-full bg-emerald-500 transition-all" :style="{ width: c.progress_percent + '%' }"></div>
                </div>
                <span class="text-xs font-semibold text-slate-600 dark:text-slate-300">{{ c.progress_percent }}%</span>
              </div>
              <div class="flex items-center justify-between mt-3">
                <span class="text-xs text-slate-400">{{ c.completed_lessons_count }} / {{ c.lessons_count }} dars</span>
                <button
                  @click="router.push(c.next_lesson_id ? `/lessons/${c.next_lesson_id}` : `/courses/${c.id}`)"
                  class="px-3 py-1.5 rounded-lg bg-brand hover:bg-brand-dark text-white text-xs font-semibold transition"
                >
                  Davom ettirish →
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Sohalar -->
      <section class="mobile-fields-section space-y-3">
        <div class="flex items-center justify-between">
          <h2 class="text-lg font-bold text-slate-900 dark:text-white">Taʼlim sohalari</h2>
          <button @click="router.push('/fields')" class="text-xs font-semibold text-brand hover:underline">Barcha sohalar →</button>
        </div>

        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <button
            v-for="f in fields.slice(0, 6)"
            :key="f.id"
            @click="router.push({ path: '/courses', query: { field: f.field_code || f.id } })"
            class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand hover:shadow-sm transition text-left flex flex-col gap-2"
          >
            <div class="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 flex items-center justify-center text-xl">
              {{ f.emoji || '📚' }}
            </div>
            <div>
              <p class="font-semibold text-sm text-slate-900 dark:text-white line-clamp-1">{{ f.nomi }}</p>
              <p class="text-xs text-slate-400">{{ f.courses_count }} ta kurs</p>
            </div>
          </button>
        </div>
      </section>

      <!-- Tavsiya etilgan kurslar & Bugungi jadval -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section class="lg:col-span-2 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="text-lg font-bold text-slate-900 dark:text-white">Mashhur kurslar</h2>
            <button @click="router.push('/courses')" class="text-xs font-semibold text-brand hover:underline">Barchasi →</button>
          </div>

          <div v-if="!featuredCourses.length" class="p-8 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-400">
            Hozircha kurslar topilmadi.
          </div>

          <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <button
              v-for="c in featuredCourses"
              :key="c.id"
              @click="router.push(`/courses/${c.id}`)"
              class="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden text-left hover:border-brand hover:shadow-md transition flex flex-col"
            >
              <img
                v-if="c.rasmi_url || c.rasmi"
                :src="mediaUrl(c.rasmi_url || c.rasmi)"
                :alt="c.nomi"
                class="w-full h-36 object-cover bg-slate-100"
              />
              <div v-else class="w-full h-36 bg-gradient-to-br from-indigo-50 to-slate-100 dark:from-indigo-950/60 dark:to-slate-800 flex items-center justify-center text-4xl">
                📘
              </div>
              <div class="p-4 flex-1 flex flex-col">
                <div class="flex items-center justify-between gap-2 text-[11px]">
                  <span class="px-2 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 font-medium">
                    {{ c.soha_nomi }}
                  </span>
                  <span class="text-slate-400">{{ c.daraja_label }}</span>
                </div>
                <h3 class="font-bold text-slate-900 dark:text-white mt-2 line-clamp-1">{{ c.nomi }}</h3>
                <p class="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-2 flex-1">{{ c.tavsifi }}</p>
                <div class="flex items-center justify-between mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
                  <span>{{ c.lessons_count }} ta dars</span>
                  <span>{{ c.davomiyligi || 'Moslashuvchan' }}</span>
                </div>
              </div>
            </button>
          </div>
        </section>

        <!-- Bugungi o'qish jadvali -->
        <section class="space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="text-lg font-bold text-slate-900 dark:text-white">Bugungi jadval</h2>
            <button @click="router.push('/activity')" class="text-xs font-semibold text-brand hover:underline">Boshqarish →</button>
          </div>

          <div class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
            <div v-if="!todaySchedule.length" class="text-center py-6 space-y-2">
              <Icon name="calendar" :size="28" class="mx-auto text-slate-300 dark:text-slate-600" />
              <p class="text-xs text-slate-500 dark:text-slate-400">Bugun uchun rejalashtirilgan mashgʻulot yoʻq.</p>
              <button
                @click="router.push('/activity')"
                class="text-xs font-semibold text-brand hover:underline"
              >
                + Jadval qoʻshish
              </button>
            </div>

            <div
              v-for="item in todaySchedule"
              :key="item.id"
              class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between gap-3"
            >
              <div class="min-w-0">
                <p class="text-sm font-semibold text-slate-900 dark:text-white truncate">{{ item.title }}</p>
                <p class="text-xs text-slate-400">{{ item.start_time?.slice(0, 5) }} • {{ item.duration_minutes }} daqiqa</p>
              </div>
              <span
                class="px-2 py-1 rounded-lg text-[11px] font-semibold shrink-0"
                :class="item.completed_today ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300' : 'bg-slate-200/70 text-slate-600 dark:bg-slate-700 dark:text-slate-300'"
              >
                {{ item.completed_today ? 'Bajarildi' : 'Rejada' }}
              </span>
            </div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>
