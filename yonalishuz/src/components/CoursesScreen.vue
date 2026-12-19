<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { enrollCourse, getKurslar, getSohalar, mediaUrl, toggleFavoriteCourse } from '../api'
import { showToast } from '../store'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const courses = ref([])
const fields = ref([])

const q = ref(String(route.query.q || ''))
const selectedField = ref(route.query.field || '')
const selectedLevel = ref('')
const scope = ref(route.query.enrolled === '1' ? 'enrolled' : route.query.favorite === '1' ? 'favorite' : 'all')

const levels = [
  { key: '', label: 'Barcha darajalar' },
  { key: 'beginner', label: 'Boshlangʻich' },
  { key: 'intermediate', label: 'Oʻrta' },
  { key: 'advanced', label: 'Yuqori' },
]

async function loadAll() {
  loading.value = true
  error.value = ''
  try {
    const [flds, crss] = await Promise.all([getSohalar(), getKurslar()])
    fields.value = flds
    courses.value = crss
  } catch (e) {
    error.value = e.message || 'Kurslarni yuklashda xatolik'
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)

watch(
  () => route.query,
  qry => {
    selectedField.value = qry.field || ''
    q.value = String(qry.q || '')
    if (qry.enrolled === '1') scope.value = 'enrolled'
    else if (qry.favorite === '1') scope.value = 'favorite'
    else scope.value = 'all'
  }
)

const filtered = computed(() => {
  const query = q.value.trim().toLowerCase()
  return courses.value.filter(c => {
    if (scope.value === 'enrolled' && !c.is_enrolled) return false
    if (scope.value === 'favorite' && !c.is_favorite) return false
    if (selectedLevel.value && c.daraja !== selectedLevel.value) return false
    if (selectedField.value) {
      const fMatch =
        String(c.soha) === String(selectedField.value) ||
        c.soha_code === selectedField.value
      if (!fMatch) return false
    }
    if (query) {
      const text = `${c.nomi} ${c.tavsifi} ${c.soha_nomi}`.toLowerCase()
      if (!text.includes(query)) return false
    }
    return true
  })
})

const groupedCourses = computed(() => {
  const groups = []
  const groupedIds = new Set()

  for (const field of fields.value) {
    const items = filtered.value.filter(course =>
      String(course.soha) === String(field.id) || course.soha_code === field.field_code
    )
    if (!items.length) continue
    items.forEach(course => groupedIds.add(course.id))
    groups.push({
      id: `field-${field.id}`,
      name: field.nomi,
      emoji: field.emoji || '📚',
      field,
      courses: items,
    })
  }

  const otherGroups = new Map()
  for (const course of filtered.value) {
    if (groupedIds.has(course.id)) continue
    const name = course.soha_nomi || 'Boshqa kurslar'
    if (!otherGroups.has(name)) otherGroups.set(name, [])
    otherGroups.get(name).push(course)
  }
  for (const [name, items] of otherGroups) {
    groups.push({ id: `other-${name}`, name, emoji: '📚', field: null, courses: items })
  }
  return groups
})

async function handleFavorite(c, e) {
  e.stopPropagation()
  try {
    const res = await toggleFavoriteCourse(c.id)
    c.is_favorite = res.is_favorite
    showToast(res.is_favorite ? 'Sevimlilarga qoʻshildi' : 'Sevimlilardan olib tashlandi')
  } catch (err) {
    showToast(err.message, 'error')
  }
}

async function handleEnrollOrOpen(c, e) {
  e.stopPropagation()
  if (c.is_enrolled) {
    router.push(c.next_lesson_id ? `/lessons/${c.next_lesson_id}` : `/courses/${c.id}`)
    return
  }
  try {
    const res = await enrollCourse(c.id)
    Object.assign(c, res.kurs)
    router.push(`/courses/${c.id}`)
  } catch (err) {
    showToast(err.message, 'error')
  }
}
</script>

<template>
  <div class="courses-screen space-y-6 sm:space-y-8">
    <header class="catalog-hero relative overflow-hidden rounded-[28px] p-5 sm:p-8 lg:p-10 text-white">
      <div class="relative z-10 max-w-2xl">
        <p class="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.14em] text-indigo-100">
          <span class="h-1.5 w-1.5 rounded-full bg-emerald-300"></span>
          Oʻrganish uchun yangi imkoniyatlar
        </p>
        <h1 class="mt-4 text-3xl font-black tracking-tight sm:text-4xl lg:text-5xl">Oʻzingizga mos<br class="hidden sm:block"> kursni toping</h1>
        <p class="mt-3 max-w-lg text-sm leading-relaxed text-indigo-100 sm:text-base">Qiziqishingizni tanlang, yangi koʻnikmalarni oʻrganing va maqsadingizga bosqichma-bosqich yaqinlashing.</p>
        <div class="mt-5 flex flex-wrap items-center gap-2 text-xs font-semibold">
          <span class="rounded-xl border border-white/15 bg-white/10 px-3 py-2">📚 {{ courses.length }} ta kurs</span>
          <span class="rounded-xl border border-white/15 bg-white/10 px-3 py-2">🧭 {{ fields.length }} ta yoʻnalish</span>
        </div>
      </div>
      <div class="catalog-hero-art" aria-hidden="true">
        <span class="catalog-orbit catalog-orbit-one"></span>
        <span class="catalog-orbit catalog-orbit-two"></span>
        <span class="catalog-cap">✦</span>
        <span class="catalog-spark catalog-spark-one">✦</span>
        <span class="catalog-spark catalog-spark-two">＋</span>
      </div>
    </header>

    <section class="catalog-tools rounded-3xl border border-slate-200 bg-white p-3 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-4">
      <div class="grid gap-3 md:grid-cols-[minmax(0,1fr)_190px_180px]">
        <label class="catalog-search flex h-12 items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 px-4 transition focus-within:border-indigo-400 focus-within:bg-white dark:border-slate-700 dark:bg-slate-800 dark:focus-within:bg-slate-900">
          <Icon name="search" :size="19" class="shrink-0 text-slate-400" />
          <input v-model="q" placeholder="Kurs yoki mavzu qidiring" class="w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-slate-400">
          <button v-if="q" @click="q = ''" type="button" class="text-xs font-semibold text-brand">Tozalash</button>
        </label>
        <select v-model="selectedField" class="h-12 rounded-2xl border border-slate-200 bg-slate-50 px-3 text-sm text-slate-700 outline-none focus:border-indigo-400 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
          <option value="">Barcha yoʻnalishlar</option>
          <option v-for="f in fields" :key="f.id" :value="f.field_code || f.id">{{ f.nomi }}</option>
        </select>
        <select v-model="selectedLevel" class="h-12 rounded-2xl border border-slate-200 bg-slate-50 px-3 text-sm text-slate-700 outline-none focus:border-indigo-400 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
          <option v-for="lvl in levels" :key="lvl.key" :value="lvl.key">{{ lvl.label }}</option>
        </select>
      </div>

      <div class="mt-3 flex gap-2 overflow-x-auto pb-1">
        <button
          v-for="s in [
            { k: 'all', l: 'Barcha kurslar' },
            { k: 'enrolled', l: 'Oʻqiyotganlarim' },
            { k: 'favorite', l: 'Saqlanganlar' },
          ]"
          :key="s.k"
          @click="scope = s.k"
          class="shrink-0 rounded-xl px-4 py-2.5 text-xs font-bold transition"
          :class="scope === s.k
            ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900'
            : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'"
        >
          {{ s.l }}
        </button>
        <span class="ml-auto hidden self-center pr-2 text-xs font-medium text-slate-400 sm:block">{{ filtered.length }} ta natija</span>
      </div>
    </section>

    <div v-if="loading" class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <div v-for="n in 6" :key="n" class="h-64 animate-pulse rounded-3xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"></div>
    </div>

    <div v-else-if="error" class="flex items-center justify-between gap-4 rounded-2xl border border-red-200 bg-red-50 p-5 dark:border-red-900 dark:bg-red-950/40">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button @click="loadAll" class="shrink-0 rounded-xl bg-red-600 px-4 py-2.5 text-xs font-bold text-white">Qayta urinish</button>
    </div>

    <div v-else-if="!filtered.length" class="rounded-3xl border border-slate-200 bg-white px-5 py-14 text-center dark:border-slate-800 dark:bg-slate-900">
      <div class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-2xl dark:bg-indigo-950/60">🔎</div>
      <h2 class="mt-4 font-bold text-slate-900 dark:text-white">Kurs topilmadi</h2>
      <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">Qidiruv soʻzini yoki tanlangan filtrlarni oʻzgartirib koʻring.</p>
      <button @click="q = ''; selectedField = ''; selectedLevel = ''; scope = 'all'" class="mt-4 text-sm font-bold text-brand hover:underline">Filtrlarni tozalash</button>
    </div>

    <div v-else class="space-y-8 sm:space-y-10">
      <section v-for="group in groupedCourses" :key="group.id" class="space-y-3">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-indigo-50 text-xl dark:bg-indigo-950/60">{{ group.emoji }}</span>
          <div class="min-w-0">
            <h2 class="truncate text-base font-extrabold text-slate-900 dark:text-white sm:text-lg">{{ group.name }}</h2>
            <p class="text-xs text-slate-500 dark:text-slate-400">{{ group.courses.length }} ta kurs</p>
          </div>
          <button
            v-if="group.field && selectedField !== (group.field.field_code || group.field.id)"
            @click="selectedField = group.field.field_code || group.field.id"
            class="ml-auto shrink-0 rounded-xl px-3 py-2 text-xs font-bold text-brand transition hover:bg-indigo-50 dark:hover:bg-indigo-950/50"
          >Shu yoʻnalish →</button>
        </div>

        <div class="catalog-course-grid grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          <article
            v-for="c in group.courses"
            :key="c.id"
            @click="router.push(`/courses/${c.id}`)"
            class="catalog-course-card group cursor-pointer overflow-hidden rounded-3xl border border-slate-200 bg-white transition duration-200 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-xl hover:shadow-indigo-950/5 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-900"
          >
            <div class="catalog-course-image relative h-44 overflow-hidden bg-gradient-to-br from-indigo-100 via-violet-50 to-sky-100 dark:from-indigo-950 dark:via-slate-800 dark:to-slate-900">
              <img v-if="c.rasmi_url || c.rasmi" :src="mediaUrl(c.rasmi_url || c.rasmi)" :alt="c.nomi" class="h-full w-full object-cover transition duration-500 group-hover:scale-105">
              <div v-else class="flex h-full w-full items-center justify-center text-6xl">🎓</div>
              <div class="absolute inset-0 bg-gradient-to-t from-slate-950/45 via-transparent to-transparent"></div>
              <span class="catalog-level absolute bottom-3 left-3 rounded-lg bg-slate-950/65 px-2.5 py-1.5 text-[10px] font-bold text-white backdrop-blur">{{ c.daraja_label }}</span>
              <button
                @click="handleFavorite(c, $event)"
                class="absolute right-3 top-3 flex h-10 w-10 items-center justify-center rounded-2xl bg-white/90 text-slate-400 shadow-sm backdrop-blur transition hover:scale-105 dark:bg-slate-900/85"
                :class="c.is_favorite ? 'text-rose-500' : ''"
                :aria-label="c.is_favorite ? 'Sevimlilardan olib tashlash' : 'Sevimlilarga qoʻshish'"
              >
                <Icon name="heart" :size="19" :class="c.is_favorite ? 'fill-rose-500' : ''" />
              </button>
              <span v-if="c.is_enrolled" class="catalog-enrolled absolute right-3 bottom-3 rounded-lg bg-emerald-500 px-2.5 py-1.5 text-[10px] font-bold text-white">Oʻqilmoqda</span>
            </div>

            <div class="flex min-h-[220px] flex-col p-4 sm:p-5">
              <p class="text-[11px] font-extrabold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">{{ c.soha_nomi }}</p>
              <h3 class="mt-1.5 line-clamp-2 text-base font-extrabold leading-snug text-slate-900 dark:text-white">{{ c.nomi }}</h3>
              <p class="mt-2 line-clamp-2 flex-1 text-xs leading-relaxed text-slate-500 dark:text-slate-400">{{ c.tavsifi || 'Ushbu kurs orqali yangi bilim va amaliy koʻnikmalarni oʻrganing.' }}</p>

              <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-slate-100 pt-3 text-[11px] font-medium text-slate-500 dark:border-slate-800 dark:text-slate-400">
                <span>▤ {{ c.lessons_count }} dars</span>
                <span>◷ {{ c.davomiyligi || 'Moslashuvchan' }}</span>
              </div>
              <div v-if="c.is_enrolled" class="mt-3">
                <div class="mb-1.5 flex justify-between text-[11px]">
                  <span class="font-medium text-slate-500 dark:text-slate-400">Oʻzlashtirish</span>
                  <span class="font-bold text-emerald-600">{{ c.progress_percent }}%</span>
                </div>
                <div class="h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div class="h-full rounded-full bg-emerald-500 transition-all" :style="{ width: c.progress_percent + '%' }"></div>
                </div>
              </div>
              <button
                @click="handleEnrollOrOpen(c, $event)"
                class="mt-4 flex h-11 w-full items-center justify-center gap-2 rounded-xl text-xs font-extrabold transition"
                :class="c.is_enrolled
                  ? 'bg-emerald-500 text-white hover:bg-emerald-600'
                  : 'bg-indigo-600 text-white hover:bg-indigo-700'"
              >
                {{ c.is_enrolled ? 'Oʻqishni davom ettirish' : 'Kursni koʻrish' }} <span aria-hidden="true">→</span>
              </button>
            </div>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.catalog-hero {
  background:
    radial-gradient(circle at 85% 20%, rgba(52, 211, 153, .2), transparent 170px),
    linear-gradient(120deg, #3730a3 0%, #5146e5 48%, #6d28d9 100%);
  box-shadow: 0 18px 44px rgba(79, 70, 229, .18);
}

.catalog-hero-art {
  position: absolute;
  width: 250px;
  height: 250px;
  right: 4%;
  top: 50%;
  transform: translateY(-50%);
  opacity: .9;
}

.catalog-orbit {
  position: absolute;
  display: block;
  border: 1px solid rgba(255, 255, 255, .2);
  border-radius: 50%;
}

.catalog-orbit-one {
  inset: 20px;
}

.catalog-orbit-two {
  inset: 48px;
}

.catalog-cap {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: rgba(255, 255, 255, .9);
  font-size: 112px;
  font-weight: 200;
}

.catalog-spark {
  position: absolute;
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, .24);
  border-radius: 17px;
  background: rgba(255, 255, 255, .12);
  color: white;
  backdrop-filter: blur(8px);
}

.catalog-spark-one {
  width: 42px;
  height: 42px;
  top: 20px;
  right: 35px;
}

.catalog-spark-two {
  width: 34px;
  height: 34px;
  left: 18px;
  bottom: 30px;
  font-size: 21px;
}

@media (max-width: 767px) {
  .catalog-hero-art {
    width: 150px;
    height: 150px;
    right: -40px;
    top: auto;
    bottom: -34px;
    transform: none;
    opacity: .55;
  }

  .catalog-cap {
    font-size: 74px;
  }

  .catalog-spark-one {
    width: 31px;
    height: 31px;
    top: 4px;
    right: 27px;
  }

  .catalog-spark-two {
    left: 3px;
    bottom: 8px;
  }

  .catalog-tools {
    position: relative;
    z-index: 1;
  }

  .catalog-course-grid {
    gap: 12px;
  }

  .catalog-course-card {
    display: grid;
    grid-template-columns: 102px minmax(0, 1fr);
    min-height: 192px;
    border-radius: 22px;
  }

  .catalog-course-image {
    height: 100%;
    min-height: 192px;
  }

  .catalog-course-image > img,
  .catalog-course-image > div:first-of-type {
    min-height: 192px;
  }

  .catalog-course-image button {
    width: 32px;
    height: 32px;
    top: 8px;
    right: 8px;
    border-radius: 12px;
  }

  .catalog-course-image button svg {
    width: 16px;
    height: 16px;
  }

  .catalog-course-image .catalog-level {
    left: 7px;
    right: 7px;
    bottom: 8px;
    width: max-content;
    max-width: calc(100% - 14px);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 9px;
  }

  .catalog-course-image .catalog-enrolled {
    display: none;
  }

  .catalog-course-card > div:last-child {
    min-height: 0;
    padding: 12px;
  }

  .catalog-course-card h3 {
    font-size: 13px;
  }

  .catalog-course-card > div:last-child > p:nth-of-type(2) {
    font-size: 11px;
    line-height: 1.4;
  }

  .catalog-course-card > div:last-child > div:nth-of-type(1) {
    gap: 4px 8px;
    font-size: 9px;
  }

  .catalog-course-card > div:last-child > button {
    height: 36px;
    margin-top: 10px;
    font-size: 10px;
  }
}

@media (max-width: 380px) {
  .catalog-course-card {
    grid-template-columns: 86px minmax(0, 1fr);
  }

  .catalog-course-card > div:last-child {
    padding: 10px;
  }
}
</style>
