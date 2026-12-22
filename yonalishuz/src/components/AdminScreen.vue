<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  adminCreateAchievement,
  adminCreateSection,
  adminDeleteCertificate,
  adminDeleteContact,
  adminDeleteSection,
  adminGetCertificates,
  adminGetContacts,
  adminGetNotifications,
  adminGetSections,
  adminSendNotification,
  adminUpdateContact,
  adminUpdateSection,
  adminCreateCourse,
  adminCreateExercise,
  adminCreateField,
  adminCreateLesson,
  adminCreateQuestion,
  adminDeleteAchievement,
  adminDeleteCourse,
  adminDeleteExercise,
  adminDeleteField,
  adminDeleteLesson,
  adminDeleteQuestion,
  adminGetAchievements,
  adminGetCourses,
  adminGetExercises,
  adminGetFields,
  adminGetLessons,
  adminGetQuestions,
  adminGetUsers,
  adminCreateUser,
  adminUpdateAchievement,
  adminUpdateCourse,
  adminUpdateExercise,
  adminUpdateField,
  adminUpdateLesson,
  adminUpdateQuestion,
  adminUpdateUser,
  getAdminStats,
} from '../api'
import { showToast, store } from '../store'

const tabs = [
  { key: 'stats', label: 'Statistika' },
  { key: 'fields', label: 'Sohalar' },
  { key: 'courses', label: 'Kurslar' },
  { key: 'lessons', label: 'Darslar' },
  { key: 'exercises', label: 'Testlar' },
  { key: 'sections', label: 'Boʻlimlar' },
  { key: 'achievements', label: 'Yutuqlar' },
  { key: 'certificates', label: 'Sertifikatlar' },
  { key: 'notifications', label: 'Bildirishnomalar' },
  { key: 'contacts', label: 'Murojaatlar' },
  { key: 'users', label: 'Foydalanuvchilar' },
]

const activeTab = ref('stats')
const loading = ref(true)

const stats = ref(null)
const fields = ref([])
const courses = ref([])
const lessons = ref([])
const exercises = ref([])
const questions = ref([])
const achievements = ref([])
const users = ref([])
const sections = ref([])
const certificates = ref([])
const contacts = ref([])
const sentNotifications = ref([])

// Boʻlimlar form
const sectionEditId = ref(null)
const sectionForm = reactive({ kurs: '', nomi: '', tartib: 1 })

// Bildirishnoma form
const notifForm = reactive({ title: '', message: '', notif_type: 'info', user: '' })
const notifSending = ref(false)

// Murojaatga javob matnlari (id -> matn)
const contactReplies = reactive({})

// Sohalar form
const fieldEditId = ref(null)
const fieldForm = reactive({ nomi: '', field_code: 'dev', emoji: '💻', tavsifi: '', tartib: 1 })
const fieldImage = ref(null)

// Kurslar form
const courseEditId = ref(null)
const courseForm = reactive({ soha: '', nomi: '', tavsifi: '', davomiyligi: '4 hafta', daraja: 'beginner', oqituvchi: '', is_published: true })
const courseImage = ref(null)

// Darslar form
const lessonEditId = ref(null)
const lessonForm = reactive({ kurs: '', bolim: '', nomi: '', video: '', matn: '', tartib: 1, davomiyligi_min: 15, xp_reward: 25 })
const lessonFiles = reactive({ video_fayl: null, pdf_material: null, qoshimcha_fayl: null })
const lessonCurrent = reactive({ video_fayl_url: null, pdf_material_url: null, qoshimcha_fayl_url: null })
const lessonSaving = ref(false)
const lessonSections = computed(() => sections.value.filter(x => x.kurs === Number(lessonForm.kurs)))
watch(() => lessonForm.kurs, () => {
  if (lessonForm.bolim && !lessonSections.value.some(x => x.id === Number(lessonForm.bolim))) lessonForm.bolim = ''
})

// Mashqlar form
const exEditId = ref(null)
const exForm = reactive({ title: '', description: '', exercise_type: 'quiz', kurs: '', dars: '', time_limit_seconds: 0, xp_per_correct: 10, bonus_xp: 15, is_published: true })
const exerciseLessons = computed(() => lessons.value.filter(lesson => !exForm.kurs || lesson.kurs === Number(exForm.kurs)))
watch(() => exForm.kurs, () => {
  if (exForm.dars && !exerciseLessons.value.some(lesson => lesson.id === Number(exForm.dars))) exForm.dars = ''
})

// Savollar form
const selectedExerciseId = ref(null)
const qEditId = ref(null)
const qForm = reactive({ question_type: 'quiz', prompt: '', hint: '', optionsText: '', correct_answer: '', explanation: '', order_index: 1 })

// Yutuqlar form
const achEditId = ref(null)
const achForm = reactive({ code: '', title: '', description: '', icon: 'trophy', xp_bonus: 50, rule_type: 'lessons_count', threshold: 1 })

async function loadAll() {
  loading.value = true
  try {
    const [st, fl, cr, ls, ex, ac, us, sc, ce, co, nt] = await Promise.all([
      getAdminStats(),
      adminGetFields(),
      adminGetCourses(),
      adminGetLessons(),
      adminGetExercises(),
      adminGetAchievements(),
      adminGetUsers(),
      adminGetSections(),
      adminGetCertificates(),
      adminGetContacts(),
      adminGetNotifications(),
    ])
    stats.value = st
    fields.value = fl
    courses.value = cr
    lessons.value = ls
    exercises.value = ex
    achievements.value = ac
    users.value = us
    sections.value = sc
    certificates.value = ce
    contacts.value = co
    sentNotifications.value = nt
    if (!sectionForm.kurs && cr.length) sectionForm.kurs = cr[0].id
    if (!courseForm.soha && fl.length) courseForm.soha = fl[0].id
    if (!lessonForm.kurs && cr.length) lessonForm.kurs = cr[0].id
    if (!selectedExerciseId.value && ex.length) {
      selectedExerciseId.value = ex[0].id
      await loadQuestions(ex[0].id)
    }
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)

// --- SOHALAR ---
function resetFieldForm() {
  fieldEditId.value = null
  Object.assign(fieldForm, { nomi: '', field_code: 'dev', emoji: '💻', tavsifi: '', tartib: 1 })
  fieldImage.value = null
}
function editField(f) {
  fieldEditId.value = f.id
  Object.assign(fieldForm, { nomi: f.nomi, field_code: f.field_code || 'other', emoji: f.emoji || '📚', tavsifi: f.tavsifi || '', tartib: f.tartib || 1 })
}
async function saveField() {
  try {
    const fd = new FormData()
    Object.entries(fieldForm).forEach(([k, v]) => fd.append(k, String(v ?? '')))
    if (fieldImage.value) fd.append('rasmi', fieldImage.value)
    if (fieldEditId.value) await adminUpdateField(fieldEditId.value, fd, true)
    else await adminCreateField(fd, true)
    showToast('Soha saqlandi!')
    resetFieldForm()
    fields.value = await adminGetFields()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeField(id) {
  if (!confirm('Sohani oʻchirasizmi?')) return
  try {
    await adminDeleteField(id)
    fields.value = await adminGetFields()
    showToast('Soha oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- KURSLAR ---
function resetCourseForm() {
  courseEditId.value = null
  Object.assign(courseForm, { soha: fields.value[0]?.id || '', nomi: '', tavsifi: '', davomiyligi: '4 hafta', daraja: 'beginner', oqituvchi: '', is_published: true })
  courseImage.value = null
}
function editCourse(c) {
  courseEditId.value = c.id
  Object.assign(courseForm, { soha: c.soha, nomi: c.nomi, tavsifi: c.tavsifi || '', davomiyligi: c.davomiyligi || '', daraja: c.daraja, oqituvchi: c.oqituvchi || '', is_published: c.is_published })
}
async function saveCourse() {
  try {
    const fd = new FormData()
    Object.entries(courseForm).forEach(([k, v]) => fd.append(k, typeof v === 'boolean' ? (v ? 'true' : 'false') : String(v ?? '')))
    if (courseImage.value) fd.append('rasmi', courseImage.value)
    if (courseEditId.value) await adminUpdateCourse(courseEditId.value, fd, true)
    else await adminCreateCourse(fd, true)
    showToast('Kurs saqlandi!')
    resetCourseForm()
    courses.value = await adminGetCourses()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeCourse(id) {
  if (!confirm('Kursni oʻchirasizmi?')) return
  try {
    await adminDeleteCourse(id)
    courses.value = await adminGetCourses()
    showToast('Kurs oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- DARSLAR ---
function resetLessonForm() {
  lessonEditId.value = null
  Object.assign(lessonForm, { kurs: courses.value[0]?.id || '', bolim: '', nomi: '', video: '', matn: '', tartib: 1, davomiyligi_min: 15, xp_reward: 25 })
  Object.assign(lessonFiles, { video_fayl: null, pdf_material: null, qoshimcha_fayl: null })
  Object.assign(lessonCurrent, { video_fayl_url: null, pdf_material_url: null, qoshimcha_fayl_url: null })
}
function editLesson(l) {
  lessonEditId.value = l.id
  Object.assign(lessonCurrent, { video_fayl_url: l.video_fayl_url, pdf_material_url: l.pdf_material_url, qoshimcha_fayl_url: l.qoshimcha_fayl_url })
  Object.assign(lessonFiles, { video_fayl: null, pdf_material: null, qoshimcha_fayl: null })
  Object.assign(lessonForm, { kurs: l.kurs, bolim: l.bolim || '', nomi: l.nomi, video: l.video || '', matn: l.matn || '', tartib: l.tartib, davomiyligi_min: l.davomiyligi_min, xp_reward: l.xp_reward })
}
async function saveLesson() {
  if (lessonSaving.value) return
  lessonSaving.value = true
  try {
    const fd = new FormData()
    Object.entries(lessonForm).forEach(([k, v]) => fd.append(k, String(v ?? '')))
    if (lessonFiles.video_fayl) fd.append('video_fayl', lessonFiles.video_fayl)
    if (lessonFiles.pdf_material) fd.append('pdf_material', lessonFiles.pdf_material)
    if (lessonFiles.qoshimcha_fayl) fd.append('qoshimcha_fayl', lessonFiles.qoshimcha_fayl)
    if (lessonEditId.value) await adminUpdateLesson(lessonEditId.value, fd, true)
    else await adminCreateLesson(fd, true)
    showToast('Dars saqlandi!')
    resetLessonForm()
    lessons.value = await adminGetLessons()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    lessonSaving.value = false
  }
}
async function removeLesson(id) {
  if (!confirm('Darsni oʻchirasizmi?')) return
  try {
    await adminDeleteLesson(id)
    lessons.value = await adminGetLessons()
    showToast('Dars oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- BOʻLIMLAR ---
function resetSectionForm() {
  sectionEditId.value = null
  Object.assign(sectionForm, { kurs: courses.value[0]?.id || '', nomi: '', tartib: 1 })
}
function editSection(x) {
  sectionEditId.value = x.id
  Object.assign(sectionForm, { kurs: x.kurs, nomi: x.nomi, tartib: x.tartib })
}
async function saveSection() {
  try {
    const body = { ...sectionForm }
    if (sectionEditId.value) await adminUpdateSection(sectionEditId.value, body)
    else await adminCreateSection(body)
    showToast('Boʻlim saqlandi!')
    resetSectionForm()
    sections.value = await adminGetSections()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeSection(id) {
  if (!confirm('Boʻlim oʻchirilsinmi? Darslar oʻchmaydi, faqat boʻlimsiz qoladi.')) return
  try {
    await adminDeleteSection(id)
    sections.value = await adminGetSections()
    lessons.value = await adminGetLessons()
    showToast('Boʻlim oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- SERTIFIKATLAR ---
async function removeCertificate(id) {
  if (!confirm('Sertifikat bekor qilinsinmi?')) return
  try {
    await adminDeleteCertificate(id)
    certificates.value = await adminGetCertificates()
    showToast('Sertifikat bekor qilindi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- BILDIRISHNOMALAR ---
async function sendNotif() {
  if (notifSending.value) return
  if (!notifForm.user && !confirm('Bildirishnoma BARCHA foydalanuvchilarga yuboriladi. Davom etasizmi?')) return
  notifSending.value = true
  try {
    const body = { title: notifForm.title, message: notifForm.message, notif_type: notifForm.notif_type }
    if (notifForm.user) body.user = notifForm.user
    const r = await adminSendNotification(body)
    showToast(`${r.sent} ta foydalanuvchiga yuborildi`)
    Object.assign(notifForm, { title: '', message: '', notif_type: 'info', user: '' })
    sentNotifications.value = await adminGetNotifications()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    notifSending.value = false
  }
}

// --- MUROJAATLAR ---
const holatLabel = { new: 'Yangi', answered: 'Javob berilgan', closed: 'Yopilgan' }
async function replyContact(c) {
  const javob = (contactReplies[c.id] || '').trim()
  if (!javob) return showToast('Javob matnini yozing', 'error')
  try {
    await adminUpdateContact(c.id, { javob })
    contactReplies[c.id] = ''
    contacts.value = await adminGetContacts()
    showToast('Javob yuborildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function closeContact(c) {
  try {
    await adminUpdateContact(c.id, { holat: 'closed' })
    contacts.value = await adminGetContacts()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeContact(id) {
  if (!confirm('Murojaat oʻchirilsinmi?')) return
  try {
    await adminDeleteContact(id)
    contacts.value = await adminGetContacts()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- MASHQLAR VA SAVOLLAR ---
async function loadQuestions(setId) {
  selectedExerciseId.value = setId
  if (!setId) return (questions.value = [])
  questions.value = await adminGetQuestions(setId)
}
function resetExForm() {
  exEditId.value = null
  Object.assign(exForm, { title: '', description: '', exercise_type: 'quiz', kurs: '', dars: '', time_limit_seconds: 0, xp_per_correct: 10, bonus_xp: 15, is_published: true })
}
function editExercise(ex) {
  exEditId.value = ex.id
  Object.assign(exForm, {
    title: ex.title,
    description: ex.description || '',
    exercise_type: ex.exercise_type,
    kurs: ex.kurs || '',
    dars: ex.dars || '',
    time_limit_seconds: ex.time_limit_seconds || 0,
    xp_per_correct: ex.xp_per_correct || 10,
    bonus_xp: ex.bonus_xp || 15,
    is_published: ex.is_published !== false,
  })
}
async function saveExercise() {
  try {
    const payload = {
      ...exForm,
      kurs: exForm.kurs ? Number(exForm.kurs) : null,
      dars: exForm.dars ? Number(exForm.dars) : null,
    }
    if (exEditId.value) await adminUpdateExercise(exEditId.value, payload)
    else await adminCreateExercise(payload)
    showToast('Test toʻplami saqlandi!')
    resetExForm()
    exercises.value = await adminGetExercises()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeExercise(id) {
  if (!confirm('Test toʻplamini oʻchirasizmi?')) return
  try {
    await adminDeleteExercise(id)
    exercises.value = await adminGetExercises()
    if (selectedExerciseId.value === id) questions.value = []
    showToast('Oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function resetQForm() {
  qEditId.value = null
  Object.assign(qForm, { question_type: 'quiz', prompt: '', hint: '', optionsText: '', correct_answer: '', explanation: '', order_index: 1 })
}
function editQuestion(q) {
  qEditId.value = q.id
  Object.assign(qForm, {
    question_type: q.question_type,
    prompt: q.prompt,
    hint: q.hint || '',
    optionsText: (q.options || []).join('\n'),
    correct_answer: q.correct_answer,
    explanation: q.explanation || '',
    order_index: q.order_index || 1,
  })
}
async function saveQuestion() {
  if (!selectedExerciseId.value) return showToast('Avval test toʻplamini tanlang', 'error')
  try {
    const options = qForm.optionsText
      .split('\n')
      .map(s => s.trim())
      .filter(Boolean)
    const payload = {
      exercise_set: selectedExerciseId.value,
      question_type: qForm.question_type,
      prompt: qForm.prompt,
      hint: qForm.hint,
      options,
      correct_answer: qForm.correct_answer,
      explanation: qForm.explanation,
      order_index: Number(qForm.order_index) || 1,
    }
    if (qEditId.value) await adminUpdateQuestion(qEditId.value, payload)
    else await adminCreateQuestion(payload)
    showToast('Savol saqlandi!')
    resetQForm()
    await loadQuestions(selectedExerciseId.value)
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeQuestion(id) {
  try {
    await adminDeleteQuestion(id)
    await loadQuestions(selectedExerciseId.value)
    showToast('Savol oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- YUTUQLAR ---
function resetAchForm() {
  achEditId.value = null
  Object.assign(achForm, { code: '', title: '', description: '', icon: 'trophy', xp_bonus: 50, rule_type: 'lessons_count', threshold: 1 })
}
function editAchievement(a) {
  achEditId.value = a.id
  Object.assign(achForm, {
    code: a.code,
    title: a.title,
    description: a.description,
    icon: a.icon || 'trophy',
    xp_bonus: a.xp_bonus || 50,
    rule_type: a.rule_type || 'lessons_count',
    threshold: a.threshold || 1,
  })
}
async function saveAchievement() {
  try {
    if (achEditId.value) await adminUpdateAchievement(achEditId.value, achForm)
    else await adminCreateAchievement(achForm)
    showToast('Yutuq saqlandi!')
    resetAchForm()
    achievements.value = await adminGetAchievements()
  } catch (e) {
    showToast(e.message, 'error')
  }
}
async function removeAchievement(id) {
  try {
    await adminDeleteAchievement(id)
    achievements.value = await adminGetAchievements()
    showToast('Yutuq oʻchirildi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// --- FOYDALANUVCHILAR ---
const adminForm = reactive({
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  phone: '',
  password: '',
})
const adminCreating = ref(false)

function resetAdminForm() {
  Object.assign(adminForm, {
    first_name: '',
    last_name: '',
    username: '',
    email: '',
    phone: '',
    password: '',
  })
}

async function createAdmin() {
  if (adminCreating.value) return
  adminCreating.value = true
  try {
    const created = await adminCreateUser({ ...adminForm })
    users.value.unshift(created)
    resetAdminForm()
    showToast('Yangi admin profil yaratildi')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    adminCreating.value = false
  }
}

async function toggleUserField(u, field) {
  try {
    const updated = await adminUpdateUser(u.id, { [field]: !u[field] })
    Object.assign(u, updated)
    showToast('Foydalanuvchi holati yangilandi')
  } catch (e) {
    showToast(e.message, 'error')
  }
}
</script>

<template>
  <div class="space-y-6">
    <div>
      <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">Admin boshqaruv paneli</h1>
      <p class="text-sm text-slate-500 dark:text-slate-400 mt-0.5">Sohalar, kurslar, darslar, testlar, yutuqlar va foydalanuvchilarni boshqaring</p>
    </div>

    <div class="flex gap-2 overflow-x-auto pb-1">
      <button
        v-for="t in tabs"
        :key="t.key"
        @click="activeTab = t.key"
        class="shrink-0 px-4 h-10 rounded-xl text-xs font-semibold border transition"
        :class="activeTab === t.key
          ? 'bg-brand border-brand text-white'
          : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'"
      >
        {{ t.label }}
      </button>
    </div>

    <div v-if="loading" class="h-64 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>

    <!-- 1. STATISTIKA -->
    <div v-else-if="activeTab === 'stats' && stats" class="space-y-6">
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
        <div v-for="[label, val] in [
          ['Foydalanuvchilar', stats.counts.users],
          ['Kurslar', stats.counts.courses],
          ['Darslar', stats.counts.lessons],
          ['Test urinishlari', stats.counts.test_attempts],
          ['Kursga yozilishlar', stats.counts.enrollments],
          ['Tugatilgan darslar', stats.counts.completed_lessons],
          ['Savollar soni', stats.counts.questions],
          ['Sertifikatlar', stats.counts.certificates],
        ]" :key="label" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <p class="text-xs text-slate-500 dark:text-slate-400">{{ label }}</p>
          <p class="text-2xl font-bold text-slate-900 dark:text-white mt-1">{{ val }}</p>
        </div>
      </div>

      <div class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3">
        <h2 class="font-bold text-slate-900 dark:text-white">Soʻnggi 7 kunlik faollik</h2>
        <div class="overflow-x-auto">
          <div class="grid grid-cols-7 gap-2 text-center text-xs min-w-[560px]">
          <div v-for="d in stats.weekly_activity" :key="d.date" class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
            <p class="font-bold">{{ d.label }}</p>
            <p class="text-brand font-semibold mt-1">{{ d.xp }} XP</p>
            <p class="text-[11px] text-slate-400">{{ d.lessons }} dars • {{ d.tests }} test</p>
          </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 2. SOHALAR -->
    <div v-else-if="activeTab === 'fields'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="saveField" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">{{ fieldEditId ? 'Sohani tahrirlash' : 'Yangi soha qoʻshish' }}</h2>
        <input v-model="fieldForm.nomi" required placeholder="Soha nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <select v-model="fieldForm.field_code" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="dev">Dasturlash (dev)</option>
          <option value="lang">Tillar (lang)</option>
          <option value="design">Dizayn (design)</option>
          <option value="biz">Biznes (biz)</option>
          <option value="science">Fan va texnologiyalar (science)</option>
          <option value="other">Boshqa sohalar (other)</option>
        </select>
        <div class="grid grid-cols-2 gap-2">
          <input v-model="fieldForm.emoji" placeholder="Emoji (💻)" class="h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
          <input v-model.number="fieldForm.tartib" type="number" min="1" placeholder="Tartib" class="h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        </div>
        <textarea v-model="fieldForm.tavsifi" rows="2" placeholder="Tavsif" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
        <input type="file" accept="image/*" @change="e => fieldImage = e.target.files?.[0]" class="text-xs w-full" />
        <div class="flex gap-2">
          <button class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Saqlash</button>
          <button v-if="fieldEditId" type="button" @click="resetFieldForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
        </div>
      </form>

      <div class="lg:col-span-2 space-y-2.5">
        <div v-for="f in fields" :key="f.id" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div>
            <p class="font-bold">{{ f.emoji }} {{ f.nomi }} <span class="text-xs text-slate-400">({{ f.courses_count }} kurs)</span></p>
            <p class="text-xs text-slate-500">{{ f.tavsifi }}</p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button @click="editField(f)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
            <button @click="removeField(f.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 3. KURSLAR -->
    <div v-else-if="activeTab === 'courses'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="saveCourse" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">{{ courseEditId ? 'Kursni tahrirlash' : 'Yangi kurs qoʻshish' }}</h2>
        <select v-model="courseForm.soha" required class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option v-for="f in fields" :key="f.id" :value="f.id">{{ f.nomi }}</option>
        </select>
        <input v-model="courseForm.nomi" required placeholder="Kurs nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <select v-model="courseForm.daraja" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="beginner">Boshlangʻich</option>
          <option value="intermediate">Oʻrta</option>
          <option value="advanced">Yuqori</option>
        </select>
        <input v-model="courseForm.davomiyligi" placeholder="Davomiyligi (masalan: 4 hafta)" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <textarea v-model="courseForm.tavsifi" rows="2" placeholder="Tavsif" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
        <input type="file" accept="image/*" @change="e => courseImage = e.target.files?.[0]" class="text-xs w-full" />
        <label class="flex items-center gap-2 text-xs"><input v-model="courseForm.is_published" type="checkbox" /> Nashr qilingan</label>
        <div class="flex gap-2">
          <button class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Saqlash</button>
          <button v-if="courseEditId" type="button" @click="resetCourseForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
        </div>
      </form>

      <div class="lg:col-span-2 space-y-2.5">
        <div v-for="c in courses" :key="c.id" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div>
            <p class="font-bold">{{ c.nomi }}</p>
            <p class="text-xs text-slate-500">{{ c.soha_nomi }} • {{ c.daraja_label }} • {{ c.lessons_count }} dars</p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button @click="editCourse(c)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
            <button @click="removeCourse(c.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 4. DARSLAR -->
    <div v-else-if="activeTab === 'lessons'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="saveLesson" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">{{ lessonEditId ? 'Darsni tahrirlash' : 'Yangi dars qoʻshish' }}</h2>
        <select v-model="lessonForm.kurs" required class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option v-for="c in courses" :key="c.id" :value="c.id">{{ c.nomi }}</option>
        </select>
        <select v-model="lessonForm.bolim" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="">Boʻlimsiz</option>
          <option v-for="x in lessonSections" :key="x.id" :value="x.id">{{ x.tartib }}. {{ x.nomi }}</option>
        </select>
        <input v-model="lessonForm.nomi" required placeholder="Dars nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <input v-model="lessonForm.video" placeholder="YouTube/Video URL (ixtiyoriy)" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <div class="grid grid-cols-3 gap-2">
          <input v-model.number="lessonForm.tartib" type="number" min="1" placeholder="Tartib" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
          <input v-model.number="lessonForm.davomiyligi_min" type="number" min="1" placeholder="Daqiqa" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
          <input v-model.number="lessonForm.xp_reward" type="number" min="5" placeholder="XP" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
        </div>
        <textarea v-model="lessonForm.matn" rows="3" placeholder="Matnli tushuntirish" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
        <div class="space-y-1.5 text-xs">
          <label class="block">Video dars fayli (MP4, WebM va boshqalar): <input type="file" accept="video/mp4,video/webm,video/quicktime,video/x-m4v" @change="e => lessonFiles.video_fayl = e.target.files?.[0]" class="mt-0.5 w-full" /><a v-if="lessonCurrent.video_fayl_url" :href="lessonCurrent.video_fayl_url" target="_blank" class="text-brand underline">Hozirgi video</a></label>
          <label class="block">PDF material: <input type="file" accept=".pdf" @change="e => lessonFiles.pdf_material = e.target.files?.[0]" class="mt-0.5 w-full" /><a v-if="lessonCurrent.pdf_material_url" :href="lessonCurrent.pdf_material_url" target="_blank" class="text-brand underline">Hozirgi PDF</a></label>
          <label class="block">Qoʻshimcha fayl: <input type="file" @change="e => lessonFiles.qoshimcha_fayl = e.target.files?.[0]" class="mt-0.5 w-full" /><a v-if="lessonCurrent.qoshimcha_fayl_url" :href="lessonCurrent.qoshimcha_fayl_url" target="_blank" class="text-brand underline">Hozirgi fayl</a></label>
        </div>
        <div class="flex gap-2">
          <button :disabled="lessonSaving" class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-60">{{ lessonSaving ? 'Yuklanmoqda…' : 'Saqlash' }}</button>
          <button v-if="lessonEditId" type="button" @click="resetLessonForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
        </div>
      </form>

      <div class="lg:col-span-2 space-y-2.5">
        <div v-for="l in lessons" :key="l.id" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div>
            <p class="font-bold">{{ l.tartib }}. {{ l.nomi }}</p>
            <p class="text-xs text-slate-500">{{ l.kurs_nomi }}<span v-if="l.bolim_nomi"> • {{ l.bolim_nomi }}</span> • {{ l.davomiyligi_min }} daq • +{{ l.xp_reward }} XP<span v-if="l.video_fayl_url"> • 🎬</span><span v-if="l.pdf_material_url"> • 📄</span></p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button @click="editLesson(l)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
            <button @click="removeLesson(l.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 5. TESTLAR VA SAVOLLAR -->
    <div v-else-if="activeTab === 'exercises'" class="space-y-6">
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form @submit.prevent="saveExercise" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
          <h2 class="font-bold">{{ exEditId ? 'Testni tahrirlash' : 'Yangi test toʻplami' }}</h2>
          <input v-model="exForm.title" required placeholder="Test nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
          <select v-model="exForm.exercise_type" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
            <option value="quiz">Variantli test</option>
            <option value="fill">Boʻsh joyni toʻldirish</option>
            <option value="order">Soʻzlarni tartiblash</option>
            <option value="qa">Savol-javob</option>
            <option value="timed">Vaqtli test</option>
          </select>
          <select v-model="exForm.kurs" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
            <option value="">Umumiy (kurssiz)</option>
            <option v-for="c in courses" :key="c.id" :value="c.id">{{ c.nomi }}</option>
          </select>
          <select v-model="exForm.dars" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
            <option value="">Darsga bogʻlanmagan</option>
            <option v-for="lesson in exerciseLessons" :key="lesson.id" :value="lesson.id">
              {{ lesson.kurs_nomi }} — {{ lesson.nomi }}
            </option>
          </select>
          <p class="text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">
            Dars videosini koʻrgandan keyin ochiladigan test uchun darsni tanlang.
          </p>
          <div class="grid grid-cols-3 gap-2">
            <input v-model.number="exForm.time_limit_seconds" type="number" min="0" placeholder="Vaqt (s)" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
            <input v-model.number="exForm.xp_per_correct" type="number" min="1" placeholder="XP" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
            <input v-model.number="exForm.bonus_xp" type="number" min="0" placeholder="Bonus" class="h-10 px-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs" />
          </div>
          <textarea v-model="exForm.description" rows="2" placeholder="Tavsif" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
          <div class="flex gap-2">
            <button class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Saqlash</button>
            <button v-if="exEditId" type="button" @click="resetExForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
          </div>
        </form>

        <div class="lg:col-span-2 space-y-2.5">
          <div
            v-for="ex in exercises"
            :key="ex.id"
            @click="loadQuestions(ex.id)"
            class="p-4 rounded-2xl border cursor-pointer flex items-center justify-between gap-3 transition"
            :class="selectedExerciseId === ex.id
              ? 'bg-indigo-50/70 dark:bg-indigo-950/30 border-brand'
              : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800'"
          >
            <div>
              <p class="font-bold">{{ ex.title }}</p>
              <p class="text-xs text-slate-500">{{ ex.exercise_type }} • {{ ex.questions_count }} savol</p>
            </div>
            <div class="flex gap-2 shrink-0">
              <button @click.stop="editExercise(ex)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
              <button @click.stop="removeExercise(ex.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
            </div>
          </div>
        </div>
      </div>

      <!-- Tanlangan testning savollari -->
      <div v-if="selectedExerciseId" class="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-4 border-t border-slate-200 dark:border-slate-800">
        <form @submit.prevent="saveQuestion" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
          <h3 class="font-bold">{{ qEditId ? 'Savolni tahrirlash' : 'Tanlangan testga savol qoʻshish' }}</h3>
          <select v-model="qForm.question_type" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
            <option value="quiz">Variantli</option>
            <option value="fill">Boʻsh joyni toʻldirish</option>
            <option value="order">Soʻzlarni tartiblash</option>
            <option value="qa">Savol-javob</option>
          </select>
          <textarea v-model="qForm.prompt" required rows="2" placeholder="Savol matni" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
          <textarea v-model="qForm.optionsText" rows="3" placeholder="Variantlar (har birini yangi qatorga yozing)" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs"></textarea>
          <input v-model="qForm.correct_answer" required placeholder="Toʻgʻri javob (variant indeksi 0,1.. yoki matn)" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
          <textarea v-model="qForm.explanation" rows="2" placeholder="Toʻgʻri javob tushuntirilishi" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-xs"></textarea>
          <div class="flex gap-2">
            <button class="flex-1 h-10 rounded-xl bg-emerald-600 text-white text-xs font-semibold">Savolni saqlash</button>
            <button v-if="qEditId" type="button" @click="resetQForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
          </div>
        </form>

        <div class="lg:col-span-2 space-y-2.5">
          <h3 class="font-bold">Savollar ({{ questions.length }})</h3>
          <div v-for="q in questions" :key="q.id" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-start justify-between gap-3">
            <div>
              <p class="font-semibold text-sm">{{ q.order_index }}. {{ q.prompt }}</p>
              <p class="text-xs text-emerald-600 mt-1">Javob: {{ q.correct_answer }}</p>
              <p class="text-xs text-slate-400 mt-0.5">{{ q.explanation }}</p>
            </div>
            <div class="flex gap-2 shrink-0">
              <button @click="editQuestion(q)" class="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs">Tahrir</button>
              <button @click="removeQuestion(q.id)" class="px-2.5 py-1 rounded-lg bg-red-50 text-red-600 text-xs">Oʻchir</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 6. YUTUQLAR -->
    <div v-else-if="activeTab === 'achievements'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="saveAchievement" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">{{ achEditId ? 'Yutuqni tahrirlash' : 'Yangi yutuq qoʻshish' }}</h2>
        <input v-model="achForm.code" required placeholder="Unikal kod (masalan: xp_1000)" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <input v-model="achForm.title" required placeholder="Yutuq nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <input v-model="achForm.description" required placeholder="Tavsif" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <select v-model="achForm.rule_type" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="lessons_count">Tugatilgan darslar soni</option>
          <option value="tests_count">Ishlangan testlar soni</option>
          <option value="perfect_test">100% natijali test</option>
          <option value="streak_days">Ketma-ket kunlar</option>
          <option value="xp_total">Umumiy XP</option>
          <option value="courses_completed">Tugatilgan kurslar</option>
        </select>
        <div class="grid grid-cols-2 gap-2">
          <input v-model.number="achForm.threshold" type="number" min="1" placeholder="Chegara" class="h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
          <input v-model.number="achForm.xp_bonus" type="number" min="10" placeholder="XP bonus" class="h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        </div>
        <div class="flex gap-2">
          <button class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Yutuqni saqlash</button>
          <button v-if="achEditId" type="button" @click="resetAchForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
        </div>
      </form>

      <div class="lg:col-span-2 space-y-2.5">
        <div v-for="a in achievements" :key="a.id" class="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div>
            <p class="font-bold">🏆 {{ a.title }} <span class="text-xs text-brand">(+{{ a.xp_bonus }} XP)</span></p>
            <p class="text-xs text-slate-500">{{ a.description }} • {{ a.rule_label }} >= {{ a.threshold }}</p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button @click="editAchievement(a)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
            <button @click="removeAchievement(a.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
          </div>
        </div>
      </div>
    </div>

    <!-- BOʻLIMLAR -->
    <div v-else-if="activeTab === 'sections'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="saveSection" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">{{ sectionEditId ? 'Boʻlimni tahrirlash' : 'Yangi boʻlim' }}</h2>
        <select v-model="sectionForm.kurs" required class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option v-for="c in courses" :key="c.id" :value="c.id">{{ c.nomi }}</option>
        </select>
        <input v-model="sectionForm.nomi" required placeholder="Boʻlim nomi" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <input v-model.number="sectionForm.tartib" type="number" min="1" placeholder="Tartib" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <div class="flex gap-2">
          <button class="flex-1 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Saqlash</button>
          <button v-if="sectionEditId" type="button" @click="resetSectionForm" class="px-3 h-10 rounded-xl border text-xs">Bekor</button>
        </div>
      </form>
      <div class="lg:col-span-2 space-y-2.5">
        <p v-if="!sections.length" class="text-sm text-slate-500">Hali boʻlim yoʻq.</p>
        <div v-for="x in sections" :key="x.id" class="p-4 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div class="min-w-0">
            <p class="font-bold truncate">{{ x.tartib }}. {{ x.nomi }}</p>
            <p class="text-xs text-slate-500">{{ x.kurs_nomi }} • {{ x.lessons_count }} dars</p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button @click="editSection(x)" class="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs font-semibold">Tahrirlash</button>
            <button @click="removeSection(x.id)" class="px-3 py-1.5 rounded-lg bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
          </div>
        </div>
      </div>
    </div>

    <!-- SERTIFIKATLAR -->
    <div v-else-if="activeTab === 'certificates'" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
      <p v-if="!certificates.length" class="p-5 text-sm text-slate-500">Hali sertifikat berilmagan.</p>
      <table v-else class="w-full text-left text-xs sm:text-sm">
        <thead class="border-b border-slate-200 dark:border-slate-800 text-slate-500">
          <tr><th class="p-4">Oʻquvchi</th><th class="p-4">Kurs</th><th class="p-4">Raqam</th><th class="p-4">Sana</th><th class="p-4"></th></tr>
        </thead>
        <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
          <tr v-for="c in certificates" :key="c.id">
            <td class="p-4 font-semibold">{{ c.username }}</td>
            <td class="p-4">{{ c.kurs_nomi }}</td>
            <td class="p-4 font-mono text-xs">{{ c.certificate_code }}</td>
            <td class="p-4 text-xs text-slate-500">{{ new Date(c.issued_at).toLocaleDateString() }}</td>
            <td class="p-4"><button @click="removeCertificate(c.id)" class="px-2.5 py-1 rounded-lg bg-red-50 text-red-600 text-xs font-medium">Bekor qilish</button></td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- BILDIRISHNOMALAR -->
    <div v-else-if="activeTab === 'notifications'" class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <form @submit.prevent="sendNotif" class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 space-y-3 self-start">
        <h2 class="font-bold">Bildirishnoma yuborish</h2>
        <select v-model="notifForm.user" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="">Barcha foydalanuvchilarga</option>
          <option v-for="u in users" :key="u.id" :value="u.id">{{ u.name }} ({{ u.email }})</option>
        </select>
        <select v-model="notifForm.notif_type" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
          <option value="info">Maʼlumot</option>
          <option value="course">Kurs</option>
          <option value="reminder">Eslatma</option>
          <option value="xp">XP bonus</option>
        </select>
        <input v-model="notifForm.title" required maxlength="150" placeholder="Sarlavha" class="w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
        <textarea v-model="notifForm.message" required rows="4" placeholder="Matn" class="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"></textarea>
        <button :disabled="notifSending" class="w-full h-10 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-60">{{ notifSending ? 'Yuborilmoqda…' : 'Yuborish' }}</button>
      </form>
      <div class="lg:col-span-2 space-y-2.5">
        <h2 class="font-bold text-sm text-slate-500">Oxirgi 30 ta bildirishnoma</h2>
        <div v-for="n in sentNotifications" :key="n.id" class="p-4 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
          <p class="font-semibold text-sm">{{ n.title }} <span class="text-xs font-normal text-slate-400">→ {{ n.username }}</span></p>
          <p class="text-xs text-slate-500 mt-0.5 break-words">{{ n.message }}</p>
        </div>
      </div>
    </div>

    <!-- MUROJAATLAR -->
    <div v-else-if="activeTab === 'contacts'" class="space-y-3">
      <p v-if="!contacts.length" class="text-sm text-slate-500">Murojaatlar yoʻq.</p>
      <div v-for="c in contacts" :key="c.id" class="p-4 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <p class="font-bold break-words">{{ c.mavzu }}</p>
            <p class="text-xs text-slate-400">{{ c.username || 'oʻchirilgan foydalanuvchi' }} • {{ new Date(c.created_at).toLocaleString() }}</p>
          </div>
          <span class="shrink-0 px-2 py-1 rounded-full text-[11px] font-semibold" :class="c.holat === 'new' ? 'bg-amber-50 text-amber-700' : c.holat === 'answered' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'">{{ holatLabel[c.holat] }}</span>
        </div>
        <p class="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-wrap break-words">{{ c.xabar }}</p>
        <p v-if="c.javob" class="text-sm p-3 rounded-xl bg-indigo-50 dark:bg-slate-800 whitespace-pre-wrap break-words"><b>Javob:</b> {{ c.javob }}</p>
        <div class="flex flex-col sm:flex-row gap-2">
          <input v-model="contactReplies[c.id]" placeholder="Javob yozing…" class="flex-1 w-full h-10 px-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm" />
          <button @click="replyContact(c)" class="px-4 h-10 rounded-xl bg-brand text-white text-xs font-semibold">Javob berish</button>
          <button v-if="c.holat !== 'closed'" @click="closeContact(c)" class="px-3 h-10 rounded-xl border text-xs">Yopish</button>
          <button @click="removeContact(c.id)" class="px-3 h-10 rounded-xl bg-red-50 text-red-600 text-xs font-semibold">Oʻchirish</button>
        </div>
      </div>
    </div>

    <!-- 7. FOYDALANUVCHILAR -->
    <div v-else-if="activeTab === 'users'" class="space-y-4">
      <form @submit.prevent="createAdmin" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <input v-model="adminForm.first_name" required placeholder="Ism *" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <input v-model="adminForm.last_name" placeholder="Familiya" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <input v-model="adminForm.username" placeholder="Username (ixtiyoriy)" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <input v-model="adminForm.email" type="email" placeholder="Email" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <input v-model="adminForm.phone" required placeholder="Telefon: +998901234567 *" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <input v-model="adminForm.password" type="password" required minlength="8" placeholder="Parol *" class="px-3 h-11 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent" />
        <button type="submit" :disabled="adminCreating" class="sm:col-span-2 lg:col-span-3 h-11 rounded-xl bg-brand text-white font-semibold disabled:opacity-60">
          {{ adminCreating ? 'Yaratilmoqda...' : 'Yangi admin yaratish' }}
        </button>
      </form>

      <div class="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
      <table class="w-full text-left text-xs sm:text-sm">
        <thead class="border-b border-slate-200 dark:border-slate-800 text-slate-500">
          <tr>
            <th class="p-4">Foydalanuvchi</th>
            <th class="p-4">XP / Daraja</th>
            <th class="p-4">Faollik</th>
            <th class="p-4">Holati</th>
            <th class="p-4">Amallar</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
          <tr v-for="u in users" :key="u.id">
            <td class="p-4">
              <p class="font-semibold">{{ u.name }}</p>
              <p class="text-xs text-slate-400">{{ u.email }} • {{ u.phone || '-' }}</p>
            </td>
            <td class="p-4">
              <p class="font-bold text-brand">{{ u.xp }} XP</p>
              <p class="text-xs text-slate-400">{{ u.level }}-daraja</p>
            </td>
            <td class="p-4 text-xs text-slate-500">
              {{ u.lessons_completed }} dars • {{ u.tests_completed }} test • {{ u.streak_days }}🔥
            </td>
            <td class="p-4">
              <span class="px-2 py-1 rounded-full text-[11px] font-semibold" :class="u.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-600'">
                {{ u.is_active ? 'Faol' : 'Bloklangan' }}
              </span>
              <span v-if="u.is_staff" class="ml-1 px-2 py-1 rounded-full bg-indigo-50 text-brand text-[11px] font-semibold">Admin</span>
            </td>
            <td class="p-4 space-x-2">
              <button
                v-if="u.id !== store.user?.id"
                @click="toggleUserField(u, 'is_active')"
                class="px-2.5 py-1 rounded-lg border text-xs font-medium"
              >
                {{ u.is_active ? 'Bloklash' : 'Faollashtirish' }}
              </button>
              <button
                v-if="u.id !== store.user?.id"
                @click="toggleUserField(u, 'is_staff')"
                class="px-2.5 py-1 rounded-lg border text-xs font-medium"
              >
                {{ u.is_staff ? 'Oddiy qilish' : 'Admin qilish' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
  </div>
</template>
