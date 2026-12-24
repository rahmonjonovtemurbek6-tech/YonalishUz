<script setup>
import CareerTest from './CareerTest.vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getKurslar, getSohalar } from '../api'

const router = useRouter()
const loading = ref(true)
const error = ref('')
const fields = ref([])
const courses = ref([])
const selectedFieldId = ref(Number(localStorage.getItem('yonalishuz_career_field')) || null)
const interests = ref([])

const options = [
  { id: 'technology', label: 'Texnologiya va muammolarni yechish', words: ['it', 'dastur', 'texnolog', 'program', 'computer'] },
  { id: 'language', label: 'Tillar va muloqot', words: ['til', 'ingliz', 'rus', 'language', 'communication'] },
  { id: 'design', label: 'Ijod va dizayn', words: ['dizayn', 'design', 'grafik', 'ijod', 'creative'] },
  { id: 'business', label: 'Biznes va tadbirkorlik', words: ['biznes', 'business', 'marketing', 'moliya', 'finance'] },
]

const selectedField = computed(() => fields.value.find(field => field.id === selectedFieldId.value))
const recommendedCourses = computed(() => {
  const list = selectedFieldId.value
    ? courses.value.filter(course => Number(course.soha) === Number(selectedFieldId.value))
    : courses.value
  return list
})

onMounted(async () => {
  try {
    const [fieldList, courseList] = await Promise.all([getSohalar(), getKurslar()])
    fields.value = fieldList
    courses.value = courseList
    if (!selectedFieldId.value && fieldList.length) selectedFieldId.value = fieldList[0].id
  } catch (e) {
    error.value = e.message || 'Yoʻnalishlar yuklanmadi'
  } finally {
    loading.value = false
  }
})

function findPath() {
  if (!interests.value.length) {
    error.value = 'Kamida bitta qiziqishni tanlang.'
    return
  }
  const ranked = fields.value.map(field => {
    const haystack = `${field.nomi || ''} ${field.tavsifi || ''} ${field.field_code || ''}`.toLowerCase()
    const score = options
      .filter(option => interests.value.includes(option.id))
      .reduce((sum, option) => sum + option.words.filter(word => haystack.includes(word)).length, 0)
    return { field, score }
  }).sort((a, b) => b.score - a.score)
  selectedFieldId.value = (ranked.find(item => item.score > 0)?.field || fields.value[0])?.id || null
  if (selectedFieldId.value) localStorage.setItem('yonalishuz_career_field', String(selectedFieldId.value))
  error.value = ''
}

function chooseField(id) {
  selectedFieldId.value = id
  localStorage.setItem('yonalishuz_career_field', String(id))
}
</script>

<template>
  <div class="space-y-6">
    <CareerTest />
    <header class="p-6 sm:p-8 rounded-3xl bg-gradient-to-br from-indigo-600 to-violet-700 text-white">
      <p class="text-xs uppercase tracking-widest text-indigo-100">Yoʻnalish testi</p>
      <h1 class="text-2xl sm:text-3xl font-bold mt-2">Qiziqishingizga mos oʻquv yoʻlini toping</h1>
      <p class="text-sm text-indigo-100 mt-2 max-w-2xl">Bir nechta qiziqishni belgilang. Sizga mos sohani va shu yoʻnalishdagi kurslarni tavsiya qilamiz.</p>
    </header>

    <div v-if="loading" class="p-6 rounded-2xl bg-white dark:bg-slate-900 animate-pulse">Yoʻnalishlar yuklanmoqda...</div>
    <div v-else-if="error" class="p-4 rounded-xl bg-amber-50 text-amber-800 text-sm">{{ error }}</div>

    <section v-if="!loading && fields.length" class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
      <h2 class="font-bold text-slate-900 dark:text-white">Sizga qaysi faoliyatlar yoqadi?</h2>
      <label v-for="option in options" :key="option.id" class="flex items-center gap-3 p-3 rounded-xl bg-slate-50 dark:bg-slate-800 cursor-pointer">
        <input v-model="interests" type="checkbox" :value="option.id" class="accent-indigo-600">
        <span class="text-sm text-slate-700 dark:text-slate-200">{{ option.label }}</span>
      </label>
      <button @click="findPath" class="px-5 py-3 rounded-xl bg-brand text-white text-sm font-semibold">Natijani koʻrish</button>
    </section>

    <section v-if="!loading && fields.length" class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p class="text-xs text-slate-500">Siz uchun tanlangan soha</p>
          <h2 class="text-xl font-bold text-slate-900 dark:text-white">{{ selectedField?.nomi || 'Sohani tanlang' }}</h2>
        </div>
        <select :value="selectedFieldId" @change="chooseField(Number($event.target.value))" class="p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm">
          <option v-for="field in fields" :key="field.id" :value="field.id">{{ field.nomi }}</option>
        </select>
      </div>
      <p class="text-sm text-slate-500">Tavsiya etilgan kurslar — bosqichma-bosqich oʻqish rejangiz.</p>
      <div v-if="!recommendedCourses.length" class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
        Bu sohada hozircha kurs yoʻq. Boshqa sohani tanlab ko‘ring.
      </div>
      <div v-else class="grid sm:grid-cols-2 gap-3">
        <button v-for="(course, index) in recommendedCourses" :key="course.id" @click="router.push(`/courses/${course.id}`)" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-left hover:border-brand">
          <p class="text-xs font-semibold text-brand">BOSQICH {{ index + 1 }} <span v-if="course.progress_percent != null">• {{ course.progress_percent }}% bajarildi</span></p>
          <p class="font-bold text-slate-900 dark:text-white mt-1">{{ course.nomi }}</p>
          <p class="text-xs text-slate-500 mt-1 line-clamp-2">{{ course.tavsifi }}</p>
          <span class="inline-block mt-3 text-xs font-semibold text-brand">{{ course.is_enrolled ? 'Davom ettirish →' : 'Kursni koʻrish →' }}</span>
        </button>
      </div>
    </section>
  </div>
</template>
