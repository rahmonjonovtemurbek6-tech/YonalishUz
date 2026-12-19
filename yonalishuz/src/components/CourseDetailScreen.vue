<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCourseDetail, getCourseReviews, mediaUrl, saveCourseReview, toggleFavoriteCourse } from '../api'
import { showToast } from '../store'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const course = ref(null)
const reviews = ref({ average_rating: 0, count: 0, my_review: null, items: [] })
const reviewRating = ref(5)
const reviewComment = ref('')
const savingReview = ref(false)
const lessonGroups = computed(() => {
  const groups = new Map()
  for (const lesson of course.value?.lessons || []) {
    const key = lesson.bolim ? `section-${lesson.bolim}` : 'unsectioned'
    if (!groups.has(key)) {
      groups.set(key, {
        id: key,
        name: lesson.bolim_nomi || 'Asosiy darslar',
        lessons: [],
      })
    }
    groups.get(key).lessons.push(lesson)
  }
  return Array.from(groups.values())
})

async function loadCourse() {
  loading.value = true
  error.value = ''
  try {
    course.value = await getCourseDetail(route.params.id)
    reviews.value = await getCourseReviews(route.params.id)
    if (reviews.value.my_review) {
      reviewRating.value = reviews.value.my_review.rating
      reviewComment.value = reviews.value.my_review.comment
    }
  } catch (e) {
    error.value = e.message || 'Kurs maʼlumotlarini yuklab boʻlmadi'
  } finally {
    loading.value = false
  }
}

async function submitReview() {
  if (!course.value || savingReview.value) return
  savingReview.value = true
  try {
    await saveCourseReview(course.value.id, {
      rating: reviewRating.value,
      comment: reviewComment.value,
    })
    reviews.value = await getCourseReviews(course.value.id)
    showToast('Bahoyingiz saqlandi')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    savingReview.value = false
  }
}

onMounted(loadCourse)

function handleEnroll() {
  startOrContinue()
}

async function handleFavorite() {
  try {
    const res = await toggleFavoriteCourse(course.value.id)
    course.value.is_favorite = res.is_favorite
    showToast(res.is_favorite ? 'Sevimlilarga qoʻshildi' : 'Sevimlilardan olib tashlandi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function startOrContinue() {
  const nextId = course.value.next_lesson_id || course.value.lessons?.[0]?.id
  if (nextId) {
    router.push(`/lessons/${nextId}`)
  } else {
    showToast('Ushbu kursga hali darslar qoʻshilmagan', 'error')
  }

  function lessonNumber(lesson) {
    return (course.value?.lessons || []).findIndex(item => item.id === lesson.id) + 1
  }
}
</script>

<template>
  <div class="space-y-6">
    <button @click="router.back()" class="inline-flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-brand">
      <Icon name="back" :size="18" /> Orqaga
    </button>

    <div v-if="loading" class="h-64 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>

    <div v-else-if="error" class="p-6 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-600 dark:text-red-300">
      {{ error }}
    </div>

    <template v-else-if="course">
      <!-- Kurs Hero -->
      <section class="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-xs">
        <div class="grid grid-cols-1 lg:grid-cols-3">
          <div class="lg:col-span-1 h-56 lg:h-full bg-slate-100 dark:bg-slate-800">
            <img
              v-if="course.rasmi_url || course.rasmi"
              :src="mediaUrl(course.rasmi_url || course.rasmi)"
              :alt="course.nomi"
              class="w-full h-full object-cover"
            />
            <div v-else class="w-full h-full flex items-center justify-center text-6xl">🎓</div>
          </div>

          <div class="lg:col-span-2 p-6 sm:p-8 flex flex-col justify-between space-y-5">
            <div>
              <div class="flex flex-wrap items-center gap-2">
                <span class="px-3 py-1 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 text-xs font-semibold">
                  {{ course.soha_nomi }}
                </span>
                <span class="px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-medium">
                  {{ course.daraja_label }}
                </span>
                <span class="text-xs text-slate-400">🎓 Mustaqil taʼlim</span>
              </div>

              <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mt-3">{{ course.nomi }}</h1>
              <p class="text-sm text-slate-600 dark:text-slate-300 mt-2 leading-relaxed">{{ course.tavsifi }}</p>

              <div class="flex flex-wrap gap-4 mt-4 text-xs text-slate-500 dark:text-slate-400">
                <span>📚 {{ course.lessons_count }} ta dars</span>
                <span>⏱ {{ course.davomiyligi || 'Moslashuvchan' }}</span>
                <span>👥 {{ course.enrolled_count }} ta oʻquvchi</span>
              </div>
            </div>

            <div class="space-y-4">
              <div v-if="course.is_enrolled">
                <div class="flex justify-between text-xs mb-1.5">
                  <span class="text-slate-500 dark:text-slate-400">
                    Bajarilish darajasi ({{ course.completed_lessons_count }} / {{ course.lessons_count }} dars)
                  </span>
                  <span class="font-bold text-emerald-600">{{ course.progress_percent }}%</span>
                </div>
                <div class="h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                  <div class="h-full bg-emerald-500 rounded-full transition-all" :style="{ width: course.progress_percent + '%' }"></div>
                </div>
              </div>

              <div class="flex flex-wrap gap-3">
                <button
                  v-if="!course.is_enrolled"
                  @click="handleEnroll"
                  class="px-6 h-11 rounded-xl bg-brand hover:bg-brand-dark text-white font-semibold text-sm transition"
                >
                  Oʻqishni boshlash
                </button>
                <button
                  v-else
                  @click="startOrContinue"
                  class="px-6 h-11 rounded-xl bg-emerald-500 hover:bg-emerald-600 text-white font-semibold text-sm transition"
                >
                  {{ course.progress_percent > 0 ? 'Kursni davom ettirish →' : 'Oʻqishni boshlash →' }}
                </button>

                <button
                  @click="handleFavorite"
                  class="px-4 h-11 rounded-xl border border-slate-200 dark:border-slate-700 font-medium text-sm flex items-center gap-2 hover:bg-slate-50 dark:hover:bg-slate-800 transition"
                >
                  <Icon name="heart" :size="18" :class="course.is_favorite ? 'text-rose-500 fill-rose-500' : 'text-slate-400'" />
                  {{ course.is_favorite ? 'Sevimlida' : 'Sevimlilarga' }}
                </button>

                <button
                  v-if="course.progress_percent === 100"
                  @click="router.push('/profile')"
                  class="px-4 h-11 rounded-xl bg-amber-500 hover:bg-amber-600 text-white font-semibold text-sm transition"
                >
                  🏆 Sertifikatni koʻrish
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="grid lg:grid-cols-[minmax(0,1fr)_minmax(280px,0.8fr)] gap-5">
        <div class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div class="flex items-center justify-between gap-3">
            <h2 class="text-lg font-bold text-slate-900 dark:text-white">Oʻquvchilar bahosi</h2>
            <span class="text-sm font-bold text-amber-500">★ {{ reviews.average_rating }} <span class="text-slate-400 font-normal">({{ reviews.count }})</span></span>
          </div>
          <div v-if="!reviews.items.length" class="text-sm text-slate-500 mt-4">Hozircha sharhlar yoʻq.</div>
          <div v-else class="mt-4 space-y-3 max-h-64 overflow-y-auto">
            <article v-for="item in reviews.items" :key="item.id" class="pb-3 border-b border-slate-100 dark:border-slate-800 last:border-0">
              <div class="flex justify-between gap-3 text-xs">
                <span class="font-semibold text-slate-800 dark:text-slate-100">{{ item.name }}</span>
                <span class="text-amber-500">★ {{ item.rating }}/5</span>
              </div>
              <p v-if="item.comment" class="text-sm text-slate-600 dark:text-slate-300 mt-1">{{ item.comment }}</p>
            </article>
          </div>
        </div>
        <form @submit.prevent="submitReview" class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <h2 class="text-lg font-bold text-slate-900 dark:text-white">Kursni baholang</h2>
          <label class="block text-xs font-medium text-slate-600 dark:text-slate-300">
            Baho
            <select v-model.number="reviewRating" class="mt-1 w-full p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
              <option v-for="score in [5, 4, 3, 2, 1]" :key="score" :value="score">{{ score }} / 5</option>
            </select>
          </label>
          <textarea v-model="reviewComment" maxlength="1000" rows="3" placeholder="Qisqa fikringiz (ixtiyoriy)" class="w-full p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm"></textarea>
          <button :disabled="savingReview" class="px-4 py-2.5 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-50">
            {{ savingReview ? 'Saqlanmoqda...' : 'Bahoni yuborish' }}
          </button>
        </form>
      </section>

      <!-- Darslar ro'yxati -->
      <section class="space-y-3">
        <h2 class="text-xl font-bold text-slate-900 dark:text-white">Kurs darslari</h2>

        <div v-if="!course.lessons?.length" class="p-8 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-sm text-slate-400">
          Bu kursga hali darslar qoʻshilmagan.
        </div>

        <div v-else class="space-y-5">
          <section v-for="group in lessonGroups" :key="group.id" class="space-y-2.5">
            <header class="flex items-center justify-between gap-3 px-1">
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-brand flex items-center justify-center shrink-0">
                  <Icon name="courses" :size="16" />
                </span>
                <h3 class="font-bold text-slate-800 dark:text-slate-100 truncate">{{ group.name }}</h3>
              </div>
              <span class="text-xs text-slate-400 shrink-0">{{ group.lessons.length }} ta dars</span>
            </header>

            <div class="space-y-2">
              <button
                v-for="lesson in group.lessons"
                :key="lesson.id"
                @click="router.push(`/lessons/${lesson.id}`)"
                class="w-full p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand transition flex items-center gap-4 text-left"
              >
                <div
                  class="w-10 h-10 rounded-xl flex items-center justify-center font-bold text-sm shrink-0"
                  :class="lesson.is_completed
                    ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'bg-indigo-50 text-brand dark:bg-indigo-950/60 dark:text-indigo-300'"
                >
                  <Icon v-if="lesson.is_completed" name="check" :size="18" :stroke="2.5" />
                  <span v-else>{{ lessonNumber(lesson) }}</span>
                </div>

                <div class="flex-1 min-w-0">
                  <p class="font-semibold text-slate-900 dark:text-white truncate">{{ lesson.nomi }}</p>
                  <p class="text-xs text-slate-400 mt-0.5">
                    ⏱ {{ lesson.davomiyligi_min }} daqiqa • +{{ lesson.xp_reward }} XP
                    <span v-if="lesson.pdf_material_url"> • 📄 PDF</span>
                  </p>
                </div>

                <span class="text-xs font-semibold text-brand shrink-0">
                  {{ lesson.is_completed ? 'Qayta koʻrish' : 'Boshlash →' }}
                </span>
              </button>
            </div>
          </section>
        </div>
      </section>

      <!-- Kursga oid mashqlar -->
      <section v-if="course.exercises?.length" class="space-y-3">
        <h2 class="text-xl font-bold text-slate-900 dark:text-white">Kurs boʻyicha test va mashqlar</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button
            v-for="ex in course.exercises"
            :key="ex.id"
            @click="router.push(`/exercises/${ex.id}`)"
            class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand text-left flex items-center justify-between gap-3 transition"
          >
            <div>
              <span class="text-[11px] font-semibold text-brand">{{ ex.type_label }}</span>
              <p class="font-bold text-slate-900 dark:text-white mt-0.5">{{ ex.title }}</p>
              <p class="text-xs text-slate-400 mt-1">{{ ex.questions_count }} ta savol</p>
            </div>
            <span class="px-3 py-1.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-brand text-xs font-semibold shrink-0">
              Boshlash →
            </span>
          </button>
        </div>
      </section>
    </template>
  </div>
</template>
