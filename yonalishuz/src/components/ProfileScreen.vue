
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  changePasswordApi,
  createTelegramLink,
  disconnectTelegram,
  getAchievements,
  getActivity,
  getCertificates,
  getExerciseHistory,
  getKurslar,
  getPushConfig,
  getTelegramStatus,
  removePushSubscription,
  savePushSubscription,
  updateMe,
} from '../api'
import { logout, setUser, showToast, store, toggleDarkMode } from '../store'
import Avatar from './Avatar.vue'
import ContactCard from './ContactCard.vue'
import Icon from './Icon.vue'

const router = useRouter()

const loading = ref(true)
const error = ref('')
const editing = ref(false)
const saving = ref(false)
const pwdSaving = ref(false)
const activeTab = ref('profile')
const telegramStatus = ref({ linked: false, username: '', bot_configured: false })
const telegramLinkUrl = ref('')
const pushEnabled = ref(false)
const deliveryBusy = ref(false)
const deliveryError = ref('')

const activity = ref(null)
const courses = ref([])
const achievements = ref({ items: [], unlocked_count: 0, total_count: 0 })
const certificates = ref([])
const attempts = ref([])

const user = computed(() => store.user || {})

const form = reactive({
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  phone: '',
  bio: '',
  daily_goal_minutes: 30,
  reminder_enabled: true,
  reminder_time: '19:00',
})

const pwd = reactive({
  old_password: '',
  new_password: '',
  confirm: '',
})

const avatarFile = ref(null)
const avatarPreview = ref('')

const learning = computed(() =>
  courses.value.filter(c => c.is_enrolled && c.progress_percent < 100)
)

const finished = computed(() =>
  courses.value.filter(c => c.is_enrolled && c.progress_percent >= 100)
)

const unlocked = computed(() =>
  (achievements.value.items || []).filter(a => a.unlocked).slice(0, 6)
)

const recentAttempts = computed(() => attempts.value.slice(0, 5))

async function loadAll() {
  loading.value = true
  error.value = ''

  try {
    const [act, crs, ach, cert, hist] = await Promise.all([
      getActivity(),
      getKurslar(),
      getAchievements(),
      getCertificates(),
      getExerciseHistory(),
    ])

    activity.value = act
    courses.value = crs
    achievements.value = ach
    certificates.value = cert
    attempts.value = hist
  } catch (e) {
    error.value = e.message || 'Maʼlumotlarni yuklab boʻlmadi'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadAll()
  loadDeliverySettings()
})

async function loadDeliverySettings() {
  deliveryError.value = ''
  try {
    telegramStatus.value = await getTelegramStatus()
  } catch (e) {
    deliveryError.value = e.message || 'Telegram ulanish holatini yuklab boʻlmadi'
  }
  try {
    if ('serviceWorker' in navigator && 'PushManager' in window) {
      const registration = await navigator.serviceWorker.getRegistration()
      pushEnabled.value = Boolean(await registration?.pushManager.getSubscription())
    }
  } catch (e) {
    deliveryError.value = deliveryError.value || e.message || 'Push sozlamalarini yuklab boʻlmadi'
  }
}

async function makeTelegramLink() {
  deliveryBusy.value = true
  deliveryError.value = ''
  try {
    const result = await createTelegramLink()
    telegramLinkUrl.value = result.url
  } catch (e) {
    deliveryError.value = e.message || 'Telegram botga ulanish havolasini yaratib boʻlmadi'
  } finally {
    deliveryBusy.value = false
  }
}

async function refreshTelegramStatus() {
  deliveryError.value = ''
  try {
    telegramStatus.value = await getTelegramStatus()
  } catch (e) {
    deliveryError.value = e.message || 'Telegram ulanish holatini tekshirib boʻlmadi'
  }
}

async function unlinkTelegram() {
  deliveryBusy.value = true
  deliveryError.value = ''
  try {
    await disconnectTelegram()
    telegramStatus.value = { ...telegramStatus.value, linked: false, username: '' }
    telegramLinkUrl.value = ''
  } catch (e) {
    deliveryError.value = e.message || 'Telegram akkauntini uzib boʻlmadi'
  } finally {
    deliveryBusy.value = false
  }
}

function decodeVapidKey(key) {
  const padding = '='.repeat((4 - key.length % 4) % 4)
  const base64 = (key + padding).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64)
  return Uint8Array.from(raw, char => char.charCodeAt(0))
}

async function togglePhonePush() {
  if (deliveryBusy.value) return
  deliveryBusy.value = true
  deliveryError.value = ''
  try {
    if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
      throw new Error('Bu brauzer push bildirishnomalarini qoʻllab-quvvatlamaydi.')
    }
    const config = await getPushConfig()
    if (!pushEnabled.value && (!config.enabled || !config.public_key)) {
      throw new Error('Push xabarnomalari serverda sozlanmagan.')
    }
    const registration = await navigator.serviceWorker.register('/sw.js')
    const currentSubscription = await registration.pushManager.getSubscription()
    if (currentSubscription) {
      await removePushSubscription(currentSubscription.endpoint)
      await currentSubscription.unsubscribe()
      pushEnabled.value = false
      return
    }

    const permission = await Notification.requestPermission()
    if (permission !== 'granted') {
      throw new Error('Bildirishnomalar uchun brauzer ruxsatini yoqing.')
    }
    const subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: decodeVapidKey(config.public_key),
    })
    try {
      await savePushSubscription(subscription.toJSON())
    } catch (e) {
      await subscription.unsubscribe()
      throw e
    }
    pushEnabled.value = true
  } catch (e) {
    deliveryError.value = e.message || 'Push xabarnomalarini sozlab boʻlmadi'
  } finally {
    deliveryBusy.value = false
  }
}

function startEdit(tab = 'profile') {
  const u = user.value

  Object.assign(form, {
    first_name: u.first_name || '',
    last_name: u.last_name || '',
    username: u.username || '',
    email: u.email || '',
    phone: u.phone || '',
    bio: u.bio || '',
    daily_goal_minutes: u.daily_goal_minutes || 30,
    reminder_enabled: u.reminder_enabled ?? true,
    reminder_time: u.reminder_time || '19:00',
  })

  Object.assign(pwd, {
    old_password: '',
    new_password: '',
    confirm: '',
  })

  avatarFile.value = null
  avatarPreview.value = ''
  activeTab.value = tab
  editing.value = true
}

function cancelEdit() {
  editing.value = false
  avatarFile.value = null

  if (avatarPreview.value) {
    URL.revokeObjectURL(avatarPreview.value)
  }

  avatarPreview.value = ''
}

function onAvatarPick(e) {
  const file = e.target.files?.[0]
  if (!file) return

  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    showToast('Faqat JPG, PNG yoki WebP rasm yuklang', 'error')
    return
  }

  if (file.size > 5 * 1024 * 1024) {
    showToast('Rasm hajmi 5 MB dan oshmasin', 'error')
    return
  }

  if (avatarPreview.value) {
    URL.revokeObjectURL(avatarPreview.value)
  }

  avatarFile.value = file
  avatarPreview.value = URL.createObjectURL(file)
}

async function saveProfile() {
  if (saving.value) return

  saving.value = true

  try {
    const fd = new FormData()

    Object.entries(form).forEach(([k, v]) => {
      fd.append(
        k,
        typeof v === 'boolean' ? (v ? 'true' : 'false') : String(v ?? '')
      )
    })

    if (avatarFile.value) {
      fd.append('avatar', avatarFile.value)
    }

    const updated = await updateMe(fd, true)

    setUser(updated)
    showToast('Profil muvaffaqiyatli yangilandi')
    cancelEdit()
  } catch (e) {
    showToast(e.message || 'Xatolik yuz berdi', 'error')
  } finally {
    saving.value = false
  }
}

async function savePassword() {
  if (!pwd.old_password || !pwd.new_password || !pwd.confirm) {
    showToast('Barcha parol maydonlarini to‘ldiring', 'error')
    return
  }

  if (pwd.new_password.length < 8) {
    showToast('Yangi parol kamida 8 ta belgidan iborat bo‘lsin', 'error')
    return
  }

  if (pwd.new_password !== pwd.confirm) {
    showToast('Yangi parollar bir xil emas', 'error')
    return
  }

  pwdSaving.value = true

  try {
    await changePasswordApi({
      old_password: pwd.old_password,
      new_password: pwd.new_password,
    })

    Object.assign(pwd, {
      old_password: '',
      new_password: '',
      confirm: '',
    })

    showToast('Parol muvaffaqiyatli yangilandi')
  } catch (e) {
    showToast(e.message || 'Parolni yangilab bo‘lmadi', 'error')
  } finally {
    pwdSaving.value = false
  }
}

async function doLogout() {
  await logout()
  router.replace({ name: 'login' })
}

function fmtMinutes(total) {
  const m = Number(total) || 0

  if (m < 60) return `${m} daq`

  const h = Math.floor(m / 60)
  const rest = m % 60

  return rest ? `${h} soat ${rest} daq` : `${h} soat`
}

function fmtDate(iso) {
  if (!iso) return ''

  try {
    return new Date(iso).toLocaleDateString('uz-UZ', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    })
  } catch {
    return ''
  }
}

const cardCls =
  'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-sm'

const inputCls =
  'w-full min-w-0 h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition'

const titleCls =
  'text-base font-extrabold text-slate-900 dark:text-white tracking-tight'
</script>

<template>
  <main class="profile-page space-y-5 sm:space-y-6">

    <!-- HEADER -->
    <header class="flex items-center justify-between gap-3">
      <div class="min-w-0">
        <h1 class="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          Profil
        </h1>
        <p class="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
          Shaxsiy kabinet va o‘quv natijalaringiz
        </p>
      </div>

      <button
        @click="doLogout"
        class="h-10 px-3 sm:px-4 shrink-0 flex items-center gap-2 rounded-xl border border-rose-200 dark:border-rose-900/50 text-rose-600 dark:text-rose-400 text-xs font-bold hover:bg-rose-50 dark:hover:bg-rose-950/30 transition"
      >
        <Icon name="logout" :size="16" />
        <span>Chiqish</span>
      </button>
    </header>

    <!-- PROFILE -->
    <section :class="cardCls" class="overflow-hidden">

      <!-- PROFILE VIEW -->
      <template v-if="!editing">

        <!-- KICHIK KO'K BLOK -->
        <div class="relative overflow-hidden bg-gradient-to-br from-indigo-600 via-indigo-600 to-blue-700 px-4 py-3 sm:px-5 sm:py-4 text-white">

          <div class="absolute -right-12 -top-24 w-52 h-52 rounded-full border border-white/10"></div>
          <div class="absolute -right-8 -bottom-32 w-60 h-60 rounded-full border border-white/10"></div>

          <div class="relative flex flex-col sm:flex-row items-center sm:items-center gap-3">

            <!-- AVATAR -->
            <div class="p-1 rounded-full bg-white/15 border border-white/20 shrink-0">
              <Avatar
                :name="user.name"
                :src="user.avatar"
                :size="68"
                ring="ring-white/20"
              />
            </div>

            <!-- USER INFO -->
            <div class="flex-1 min-w-0 text-center sm:text-left">

              <div class="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                <h2 class="text-lg sm:text-xl font-extrabold break-words">
                  {{ user.name || 'Foydalanuvchi' }}
                </h2>

                <span class="px-2.5 py-1 rounded-full bg-white/15 border border-white/20 text-[10px] font-bold">
                  ⭐ {{ user.level_title || 'Boshlovchi' }}
                </span>
              </div>

              <p class="text-xs text-indigo-100 mt-0.5">
                @{{ user.username }}
              </p>

              <p class="text-xs text-indigo-100/80 mt-2 leading-relaxed line-clamp-2">
                {{ user.bio || "O'zingiz haqingizda qisqacha yozing." }}
              </p>

              <div class="flex flex-wrap justify-center sm:justify-start gap-x-4 gap-y-1.5 mt-2.5 text-[11px] text-indigo-100/90">

                <span v-if="user.email" class="flex items-center gap-1.5 break-all">
                  <Icon name="mail" :size="13" />
                  {{ user.email }}
                </span>

                <span v-if="user.phone" class="flex items-center gap-1.5">
                  <Icon name="phone" :size="13" />
                  {{ user.phone }}
                </span>

              </div>
            </div>

            <!-- DUMALOQ ICON TUGMALAR -->
            <div class="flex sm:flex-col gap-2 shrink-0">

              <button
                @click="startEdit('profile')"
                title="Profilni tahrirlash"
                aria-label="Profilni tahrirlash"
                class="w-9 h-9 rounded-full bg-white text-indigo-700 flex items-center justify-center hover:bg-indigo-50 transition shadow-md"
              >
                <Icon name="edit" :size="16" />
              </button>

              <button
                @click="toggleDarkMode"
                :title="store.darkMode ? 'Yorug‘ rejim' : 'Tungi rejim'"
                aria-label="Mavzuni almashtirish"
                class="w-9 h-9 rounded-full bg-white/15 border border-white/25 text-white flex items-center justify-center hover:bg-white/25 transition"
              >
                <Icon :name="store.darkMode ? 'sun' : 'moon'" :size="16" />
              </button>

              <button
                @click="startEdit('security')"
                title="Parol va xavfsizlik"
                aria-label="Parol va xavfsizlik"
                class="w-9 h-9 rounded-full bg-white/15 border border-white/25 text-white flex items-center justify-center hover:bg-white/25 transition"
              >
                <Icon name="lock" :size="16" />
              </button>

            </div>
          </div>
        </div>

        <!-- XP -->
        <div class="px-4 py-3 sm:px-5 sm:py-4">

          <div class="flex justify-between items-center gap-3 mb-2">
            <p class="text-xs font-bold text-slate-500 dark:text-slate-400">
              <span class="text-indigo-600 dark:text-indigo-400">
                LVL {{ user.level || 1 }}
              </span>
              · Tajriba darajasi
            </p>

            <p class="text-xs font-extrabold text-slate-800 dark:text-white">
              {{ user.xp || 0 }} XP
            </p>
          </div>

          <div class="h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
            <div
              class="h-full rounded-full bg-gradient-to-r from-indigo-500 to-blue-500 transition-all"
              :style="{ width: Math.min(100, user.level_progress_percent || 0) + '%' }"
            ></div>
          </div>

          <div class="flex justify-between mt-2 text-[10px] text-slate-400">
            <span>{{ user.level_title || 'Boshlovchi' }}</span>
            <span>Keyingi daraja: {{ user.next_level_xp || 0 }} XP</span>
          </div>
        </div>
      </template>

      <!-- EDIT PANEL -->
      <div v-else class="p-4 sm:p-6">

        <div class="flex items-center justify-between gap-3 mb-5">
          <div>
            <h2 class="text-lg font-extrabold text-slate-900 dark:text-white">
              Hisob sozlamalari
            </h2>
            <p class="text-xs text-slate-400 mt-1">
              Profil va xavfsizlik sozlamalari
            </p>
          </div>

          <button
            @click="cancelEdit"
            title="Yopish"
            aria-label="Yopish"
            class="w-9 h-9 shrink-0 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 flex items-center justify-center hover:bg-rose-100 hover:text-rose-600 transition"
          >
            <Icon name="x" :size="17" />
          </button>
        </div>

        <!-- TABS -->
        <div class="flex gap-2 p-1 rounded-xl bg-slate-100 dark:bg-slate-800 mb-5">

          <button
            @click="activeTab = 'profile'"
            :class="activeTab === 'profile'
              ? 'bg-white dark:bg-slate-700 text-indigo-600 dark:text-indigo-400 shadow-sm'
              : 'text-slate-500 dark:text-slate-400'"
            class="flex-1 h-9 rounded-lg text-xs sm:text-sm font-bold flex items-center justify-center gap-2 transition"
          >
            <Icon name="user" :size="15" />
            Profil
          </button>

          <button
            @click="activeTab = 'security'"
            :class="activeTab === 'security'
              ? 'bg-white dark:bg-slate-700 text-indigo-600 dark:text-indigo-400 shadow-sm'
              : 'text-slate-500 dark:text-slate-400'"
            class="flex-1 h-9 rounded-lg text-xs sm:text-sm font-bold flex items-center justify-center gap-2 transition"
          >
            <Icon name="shield" :size="15" />
            Xavfsizlik
          </button>

        </div>

        <!-- PROFILE SETTINGS -->
        <div v-if="activeTab === 'profile'" class="space-y-5">

          <!-- AVATAR -->
          <div class="flex flex-col sm:flex-row items-center gap-4 p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/50">

            <Avatar
              :name="user.name"
              :src="avatarPreview || user.avatar"
              :size="68"
              ring="ring-indigo-100 dark:ring-indigo-900"
            />

            <div class="text-center sm:text-left">
              <p class="text-sm font-bold text-slate-900 dark:text-white">
                Profil rasmi
              </p>
              <p class="text-xs text-slate-400 mt-1">
                JPG, PNG yoki WebP · Maksimal 5 MB
              </p>

              <label class="inline-flex mt-3 h-9 px-4 rounded-xl bg-indigo-600 text-white text-xs font-bold items-center gap-2 cursor-pointer hover:bg-indigo-700 transition">
                <Icon name="image" :size="15" />
                Rasm tanlash
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  class="hidden"
                  @change="onAvatarPick"
                />
              </label>
            </div>
          </div>

          <!-- PERSONAL INFO -->
          <form @submit.prevent="saveProfile" class="space-y-4">

            <div>
              <h3 class="text-sm font-extrabold text-slate-800 dark:text-white mb-3">
                Shaxsiy ma'lumotlar
              </h3>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">

                <label class="field-label">
                  Ism
                  <input
                    v-model="form.first_name"
                    required
                    maxlength="150"
                    placeholder="Ismingiz"
                    :class="inputCls"
                  />
                </label>

                <label class="field-label">
                  Familiya
                  <input
                    v-model="form.last_name"
                    maxlength="150"
                    placeholder="Familiyangiz"
                    :class="inputCls"
                  />
                </label>

                <label class="field-label">
                  Username
                  <input
                    v-model="form.username"
                    required
                    minlength="3"
                    maxlength="150"
                    placeholder="Username"
                    :class="inputCls"
                  />
                </label>

                <label class="field-label">
                  Email
                  <input
                    v-model="form.email"
                    type="email"
                    required
                    placeholder="Email"
                    :class="inputCls"
                  />
                </label>

                <label class="field-label">
                  Telefon
                  <input
                    v-model="form.phone"
                    placeholder="+998901234567"
                    :class="inputCls"
                  />
                </label>

                <label class="field-label">
                  Kunlik maqsad (daqiqa)
                  <input
                    v-model.number="form.daily_goal_minutes"
                    type="number"
                    min="5"
                    max="360"
                    :class="inputCls"
                  />
                </label>

              </div>
            </div>

            <label class="field-label">
              O'zim haqimda
              <textarea
                v-model="form.bio"
                rows="3"
                maxlength="500"
                placeholder="O'zingiz haqingizda yozing..."
                class="w-full p-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none"
              ></textarea>
            </label>

            <!-- REMINDERS -->
            <div class="p-4 rounded-2xl border border-slate-200 dark:border-slate-700">

              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 flex items-center justify-center">
                  <Icon name="bell" :size="19" />
                </div>

                <div class="flex-1">
                  <p class="text-sm font-bold text-slate-800 dark:text-white">
                    Kunlik eslatma
                  </p>
                  <p class="text-[11px] text-slate-400">
                    O'qishni eslatib turish sozlamasi
                  </p>
                </div>

                <input
                  v-model="form.reminder_enabled"
                  type="checkbox"
                  class="w-5 h-5 accent-indigo-600"
                />
              </div>

              <div v-if="form.reminder_enabled" class="mt-4">
                <label class="field-label">
                  Eslatma vaqti
                  <input
                    v-model="form.reminder_time"
                    type="time"
                    :class="inputCls"
                  />
                </label>
              </div>
            </div>

            <section class="grid gap-3 sm:grid-cols-2">
              <div class="rounded-2xl border border-slate-200 p-4 dark:border-slate-700">
                <div class="flex items-start gap-3">
                  <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sky-50 text-xl dark:bg-sky-950/50">✈️</span>
                  <div class="min-w-0 flex-1">
                    <p class="text-sm font-bold text-slate-800 dark:text-white">Telegram xabarlari</p>
                    <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                      {{ telegramStatus.linked ? `Ulangan${telegramStatus.username ? ` · @${telegramStatus.username}` : ''}` : 'Akkauntingizni botga bogʻlang' }}
                    </p>
                  </div>
                </div>
                <div class="mt-3 flex flex-wrap gap-2">
                  <button
                    v-if="!telegramStatus.linked"
                    type="button"
                    @click="makeTelegramLink"
                    :disabled="deliveryBusy || !telegramStatus.bot_configured"
                    class="rounded-xl bg-sky-600 px-3 py-2 text-xs font-bold text-white transition hover:bg-sky-700 disabled:opacity-50"
                  >{{ deliveryBusy ? 'Tayyorlanmoqda...' : 'Telegramni ulash' }}</button>
                  <button
                    v-if="telegramLinkUrl"
                    type="button"
                    @click="refreshTelegramStatus"
                    class="rounded-xl border border-slate-200 px-3 py-2 text-xs font-bold text-slate-600 dark:border-slate-700 dark:text-slate-300"
                  >Holatni yangilash</button>
                  <button
                    v-if="telegramStatus.linked"
                    type="button"
                    @click="unlinkTelegram"
                    :disabled="deliveryBusy"
                    class="rounded-xl border border-rose-200 px-3 py-2 text-xs font-bold text-rose-600 dark:border-rose-900"
                  >Uzish</button>
                  <a
                    v-if="telegramLinkUrl"
                    :href="telegramLinkUrl"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="rounded-xl bg-sky-600 px-3 py-2 text-xs font-bold text-white"
                  >Botni ochish ↗</a>
                </div>
                <p v-if="!telegramStatus.bot_configured && !telegramStatus.linked" class="mt-2 text-[10px] text-amber-600 dark:text-amber-400">
                  Bot server sozlamalariga ulanmagan.
                </p>
              </div>

              <div class="rounded-2xl border border-slate-200 p-4 dark:border-slate-700">
                <div class="flex items-start gap-3">
                  <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-xl dark:bg-indigo-950/50">🔔</span>
                  <div class="min-w-0 flex-1">
                    <p class="text-sm font-bold text-slate-800 dark:text-white">Telefon bildirishnomalari</p>
                    <p class="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
                      {{ pushEnabled ? 'Bu qurilmada yoqilgan' : 'Yangi xabarlarni telefonda oling' }}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  @click="togglePhonePush"
                  :disabled="deliveryBusy"
                  class="mt-3 rounded-xl px-3 py-2 text-xs font-bold text-white transition disabled:opacity-50"
                  :class="pushEnabled ? 'bg-slate-600 hover:bg-slate-700' : 'bg-indigo-600 hover:bg-indigo-700'"
                >{{ deliveryBusy ? 'Bajarilmoqda...' : pushEnabled ? 'Oʻchirish' : 'Yoqish' }}</button>
                <p class="mt-2 text-[10px] text-slate-400">iPhone’da push uchun saytni Home Screen’ga qoʻshing.</p>
              </div>
            </section>
            <p v-if="deliveryError" role="alert" class="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 dark:bg-rose-950/40 dark:text-rose-300">{{ deliveryError }}</p>

            <!-- SAVE BUTTONS -->
            <div class="flex flex-col-reverse sm:flex-row gap-2 pt-2">

              <button
                type="button"
                @click="cancelEdit"
                class="h-11 px-5 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 text-sm font-bold hover:bg-slate-50 dark:hover:bg-slate-800 transition"
              >
                Bekor qilish
              </button>

              <button
                type="submit"
                :disabled="saving"
                class="h-11 px-6 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-bold disabled:opacity-50 transition"
              >
                {{ saving ? 'Saqlanmoqda...' : 'O‘zgarishlarni saqlash' }}
              </button>

            </div>
          </form>
        </div>

        <!-- SECURITY SETTINGS -->
        <div v-else class="space-y-5">

          <div class="p-4 rounded-2xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/50 flex items-center gap-3">
            <div class="w-10 h-10 shrink-0 rounded-xl bg-indigo-100 dark:bg-indigo-900/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Icon name="shield-check" :size="20" />
            </div>

            <div>
              <p class="text-sm font-bold text-slate-900 dark:text-white">
                Hisobingiz xavfsizligi
              </p>
              <p class="text-xs text-slate-500 dark:text-slate-400 mt-1">
                Hisobingizni himoyalash uchun parolingizni yangilang.
              </p>
            </div>
          </div>

          <!-- PASSWORD FORM -->
          <form @submit.prevent="savePassword" class="space-y-4">

            <h3 class="text-sm font-extrabold text-slate-800 dark:text-white">
              Parolni o'zgartirish
            </h3>

            <label class="field-label">
              Joriy parol
              <input
                v-model="pwd.old_password"
                type="password"
                required
                autocomplete="current-password"
                placeholder="Joriy parolingiz"
                :class="inputCls"
              />
            </label>

            <label class="field-label">
              Yangi parol
              <input
                v-model="pwd.new_password"
                type="password"
                required
                minlength="8"
                autocomplete="new-password"
                placeholder="Kamida 8 ta belgi"
                :class="inputCls"
              />
            </label>

            <label class="field-label">
              Yangi parolni takrorlang
              <input
                v-model="pwd.confirm"
                type="password"
                required
                minlength="8"
                autocomplete="new-password"
                placeholder="Yangi parolni qayta kiriting"
                :class="inputCls"
              />
            </label>

            <button
              type="submit"
              :disabled="pwdSaving"
              class="w-full sm:w-auto h-11 px-6 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-bold disabled:opacity-50 transition"
            >
              {{ pwdSaving ? 'Yangilanmoqda...' : 'Parolni yangilash' }}
            </button>

          </form>

          <div class="border-t border-slate-200 dark:border-slate-800 pt-5">
            <p class="text-xs text-slate-500 dark:text-slate-400">
              Xavfsizlik uchun parolingizni hech kimga bermang va boshqa saytlardagi parollardan foydalanmang.
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- LOADING -->
    <div v-if="loading" class="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <div
        v-for="n in 4"
        :key="n"
        :class="[cardCls, 'h-32 animate-pulse bg-slate-100 dark:bg-slate-800']"
      ></div>
    </div>

    <!-- ERROR -->
    <div v-else-if="error" class="p-5 rounded-2xl bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900">
      <p class="text-sm text-red-600 dark:text-red-300">{{ error }}</p>
      <button
        @click="loadAll"
        class="mt-3 px-4 py-2 rounded-xl bg-red-600 text-white text-xs font-bold"
      >
        Qayta urinish
      </button>
    </div>

    <template v-else-if="activity">

      <!-- STATISTICS -->
      <section>
        <div class="flex items-center justify-between mb-3">
          <h2 :class="titleCls">Umumiy statistika</h2>
          <span class="text-[10px] sm:text-xs text-slate-400">O'quv natijalari</span>
        </div>

        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">

          <div :class="[cardCls, 'stat-card border-l-4 border-l-orange-400']">
            <div class="stat-icon bg-orange-50 dark:bg-orange-950/40 text-orange-500">🔥</div>
            <p class="stat-name">Ketma-ket kunlar</p>
            <p class="stat-value">{{ activity.totals.streak_days }} kun</p>
            <p class="stat-desc">Rekord: {{ activity.totals.longest_streak }} kun</p>
          </div>

          <div :class="[cardCls, 'stat-card border-l-4 border-l-indigo-500']">
            <div class="stat-icon bg-indigo-50 dark:bg-indigo-950/40 text-indigo-500">◷</div>
            <p class="stat-name">O'qish vaqti</p>
            <p class="stat-value text-indigo-600 dark:text-indigo-400">
              {{ fmtMinutes(activity.totals.total_minutes) }}
            </p>
            <p class="stat-desc">Umumiy vaqt</p>
          </div>

          <div :class="[cardCls, 'stat-card border-l-4 border-l-blue-500']">
            <div class="stat-icon bg-blue-50 dark:bg-blue-950/40 text-blue-500">📚</div>
            <p class="stat-name">Tugatilgan darslar</p>
            <p class="stat-value">{{ activity.totals.total_lessons_completed }}</p>
            <p class="stat-desc">{{ activity.totals.total_tests_completed }} ta test</p>
          </div>

          <div :class="[cardCls, 'stat-card border-l-4 border-l-emerald-500']">
            <div class="stat-icon bg-emerald-50 dark:bg-emerald-950/40 text-emerald-500">🎓</div>
            <p class="stat-name">Sertifikatlar</p>
            <p class="stat-value text-emerald-600">
              {{ activity.totals.certificates_count }}
            </p>
            <p class="stat-desc">{{ activity.totals.completed_courses_count }} ta kurs tugagan</p>
          </div>

        </div>
      </section>

      <!-- LAST LESSON -->
      <router-link
        v-if="activity.last_lesson"
        :to="`/lessons/${activity.last_lesson.id}`"
        :class="[cardCls, 'last-lesson group flex items-center gap-3 sm:gap-4 p-4 sm:p-5 hover:border-indigo-400 transition']"
      >
        <div class="w-12 h-12 sm:w-14 sm:h-14 shrink-0 rounded-2xl bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 flex items-center justify-center text-xl">
          ▶
        </div>

        <div class="flex-1 min-w-0">
          <p class="text-[10px] font-bold text-indigo-500">OXIRGI KO'RILGAN DARS</p>
          <h3 class="text-sm sm:text-base font-bold text-slate-900 dark:text-white truncate mt-1">
            {{ activity.last_lesson.nomi }}
          </h3>
          <p class="text-xs text-slate-400 truncate mt-0.5">
            {{ activity.last_lesson.kurs_nomi }}
          </p>
        </div>

        <div class="w-10 h-10 shrink-0 rounded-full bg-indigo-600 text-white flex items-center justify-center group-hover:bg-indigo-700">
          →
        </div>
      </router-link>

      <!-- WEEKLY + TESTS -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">

        <!-- WEEKLY -->
        <section :class="[cardCls, 'p-4 sm:p-6']">

          <div class="flex items-center justify-between gap-2 mb-6">
            <div>
              <h2 :class="titleCls">Haftalik faollik</h2>
              <p class="text-xs text-slate-400 mt-1">Oxirgi 7 kun</p>
            </div>

            <div class="text-right">
              <p class="text-lg font-extrabold text-indigo-600 dark:text-indigo-400">
                {{ activity.weekly_total_hours }} soat
              </p>
              <p class="text-[10px] text-slate-400">{{ activity.weekly_xp }} XP</p>
            </div>
          </div>

          <div class="flex items-end justify-between gap-2 h-36 sm:h-40">
            <div
              v-for="d in activity.weekly"
              :key="d.date"
              class="flex-1 flex flex-col items-center justify-end gap-2 h-full min-w-0"
            >
              <div class="text-[9px] text-slate-400">
                {{ d.minutes ? d.minutes + 'm' : '' }}
              </div>

              <div class="w-full flex-1 flex items-end justify-center">
                <div
                  class="w-full max-w-9 rounded-t-lg"
                  :class="d.is_today ? 'bg-indigo-600' : 'bg-indigo-100 dark:bg-indigo-950'"
                  :style="{ height: Math.min(100, Math.max(6, Number(d.percent) || 0)) + '%' }"
                ></div>
              </div>

              <span
                class="text-[10px] font-semibold"
                :class="d.is_today ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-400'"
              >
                {{ d.label }}
              </span>
            </div>
          </div>

          <div class="mt-6 p-3 sm:p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60">
            <div class="flex items-center justify-between gap-2 mb-2">
              <p class="text-xs font-bold text-slate-700 dark:text-slate-300">Bugungi maqsad</p>
              <p class="text-xs font-bold text-indigo-600 dark:text-indigo-400">
                {{ activity.today.minutes_studied }} / {{ activity.today.daily_goal_minutes }} daq
              </p>
            </div>

            <div class="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
              <div
                class="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-400"
                :style="{ width: Math.min(100, activity.today.progress_percent || 0) + '%' }"
              ></div>
            </div>
          </div>
        </section>

        <!-- TESTS -->
        <section :class="[cardCls, 'p-4 sm:p-6']">
          <div class="flex items-center justify-between mb-4">
            <div>
              <h2 :class="titleCls">Test natijalari</h2>
              <p class="text-xs text-slate-400 mt-1">So'nggi urinishlar</p>
            </div>

            <router-link to="/exercises" class="text-xs font-bold text-indigo-600 dark:text-indigo-400">
              Barchasi →
            </router-link>
          </div>

          <p v-if="!recentAttempts.length" class="text-sm text-slate-500 py-8 text-center">
            Hali test topshirilmagan.
          </p>

          <div v-else class="space-y-2">
            <div
              v-for="a in recentAttempts"
              :key="a.id"
              class="flex items-center gap-3 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60"
            >
              <div class="w-10 h-10 shrink-0 rounded-xl bg-white dark:bg-slate-900 flex items-center justify-center">
                📝
              </div>

              <div class="flex-1 min-w-0">
                <p class="text-sm font-bold text-slate-800 dark:text-white truncate">
                  {{ a.exercise_title }}
                </p>
                <p class="text-[10px] text-slate-400 mt-1">
                  {{ fmtDate(a.created_at) }} · {{ a.score }}/{{ a.total_questions }}
                </p>
              </div>

              <span
                class="shrink-0 px-2.5 py-1 rounded-lg text-xs font-extrabold"
                :class="a.percentage === 100
                  ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                  : 'bg-amber-100 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300'"
              >
                {{ a.percentage }}%
              </span>
            </div>
          </div>
        </section>
      </div>

      <!-- COURSES -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">

        <!-- LEARNING -->
        <section :class="[cardCls, 'p-4 sm:p-6']">
          <div class="flex items-center justify-between mb-4">
            <div>
              <h2 :class="titleCls">O'rganilayotgan kurslar</h2>
              <p class="text-xs text-slate-400 mt-1">{{ learning.length }} ta faol kurs</p>
            </div>

            <router-link to="/courses" class="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 flex items-center justify-center">
              →
            </router-link>
          </div>

          <p v-if="!learning.length" class="text-sm text-slate-500 py-5">
            Hozircha faol kurs yo'q.
            <router-link to="/courses" class="text-indigo-600 font-bold">Kurs tanlash →</router-link>
          </p>

          <div class="space-y-3">
            <router-link
              v-for="c in learning"
              :key="c.id"
              :to="`/courses/${c.id}`"
              class="block p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 hover:ring-1 hover:ring-indigo-400 transition"
            >
              <div class="flex justify-between gap-3">
                <p class="text-sm font-bold text-slate-800 dark:text-white truncate">
                  {{ c.nomi }}
                </p>
                <span class="text-xs font-extrabold text-indigo-600 shrink-0">
                  {{ c.progress_percent }}%
                </span>
              </div>

              <p class="text-[11px] text-slate-400 mt-1">
                {{ c.completed_lessons_count }}/{{ c.lessons_count }} ta dars
              </p>

              <div class="h-2 rounded-full bg-slate-200 dark:bg-slate-700 mt-3 overflow-hidden">
                <div
                  class="h-full rounded-full bg-indigo-600"
                  :style="{ width: c.progress_percent + '%' }"
                ></div>
              </div>
            </router-link>
          </div>
        </section>

        <!-- FINISHED -->
        <section :class="[cardCls, 'p-4 sm:p-6']">
          <div class="mb-4">
            <h2 :class="titleCls">Tugatilgan kurslar</h2>
            <p class="text-xs text-slate-400 mt-1">Kurslar va sertifikatlaringiz</p>
          </div>

          <p v-if="!finished.length && !certificates.length" class="text-sm text-slate-500 py-5">
            Hali kurs tugatilmagan.
          </p>

          <div class="space-y-3">
            <router-link
              v-for="c in finished"
              :key="'f' + c.id"
              :to="`/courses/${c.id}`"
              class="flex items-center gap-3 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-100 dark:border-emerald-900/50"
            >
              <div class="w-10 h-10 rounded-xl bg-white dark:bg-slate-900 flex items-center justify-center shrink-0">
                ✅
              </div>
              <div class="min-w-0">
                <p class="text-sm font-bold text-slate-800 dark:text-white truncate">
                  {{ c.nomi }}
                </p>
                <p class="text-[10px] text-emerald-600 dark:text-emerald-400 mt-1">
                  Kurs tugatilgan
                </p>
              </div>
            </router-link>

            <div
              v-for="s in certificates"
              :key="'s' + s.id"
              class="flex items-center gap-3 p-3 rounded-xl bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/50"
            >
              <div class="w-10 h-10 rounded-xl bg-white dark:bg-slate-900 flex items-center justify-center shrink-0">
                🎓
              </div>
              <div class="min-w-0">
                <p class="text-sm font-bold text-slate-800 dark:text-white truncate">
                  {{ s.kurs_nomi }}
                </p>
                <p class="text-[10px] text-slate-500 mt-1">
                  {{ fmtDate(s.issued_at) }}
                </p>
                <p class="text-[10px] font-mono text-amber-700 dark:text-amber-400 mt-1 break-all">
                  {{ s.certificate_code }}
                </p>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- ACHIEVEMENTS -->
      <section :class="[cardCls, 'p-4 sm:p-6']">
        <div class="flex items-center justify-between gap-3 mb-4">
          <div>
            <h2 :class="titleCls">Yutuqlar</h2>
            <p class="text-xs text-slate-400 mt-1">Siz qo'lga kiritgan mukofotlar</p>
          </div>

          <router-link
            to="/achievements"
            class="shrink-0 px-3 py-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 dark:text-indigo-400 text-xs font-bold"
          >
            {{ achievements.unlocked_count }}/{{ achievements.total_count }} →
          </router-link>
        </div>

        <p v-if="!unlocked.length" class="text-sm text-slate-500 py-5">
          Hali yutuq ochilmagan. Birinchi darsni tugating!
        </p>

        <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
          <div
            v-for="a in unlocked"
            :key="a.id"
            class="p-3 sm:p-4 rounded-xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/50"
          >
            <div class="text-2xl mb-2">🏆</div>
            <p class="text-xs sm:text-sm font-bold text-slate-800 dark:text-white line-clamp-2">
              {{ a.title }}
            </p>
            <p class="text-[10px] text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">
              {{ a.description }}
            </p>
          </div>
        </div>
      </section>

    </template>

    <ContactCard />

  </main>
</template>

<style scoped>
.profile-page {
  width: 100%;
  min-width: 0;
  overflow-wrap: anywhere;
}

.section-title {
  font-size: 15px;
  font-weight: 800;
  color: #1e293b;
  letter-spacing: -0.3px;
}

.field-label {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
}

.stat-card {
  padding: 17px;
  min-width: 0;
  overflow: hidden;
  transition: border-color 0.2s;
}

.stat-icon {
  width: 37px;
  height: 37px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 19px;
}

.stat-name {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  margin-top: 13px;
  line-height: 1.4;
}

.stat-value {
  font-size: clamp(19px, 2.5vw, 28px);
  font-weight: 800;
  letter-spacing: -0.8px;
  color: #0f172a;
  margin-top: 8px;
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.stat-desc {
  font-size: 10px;
  color: #94a3b8;
  margin-top: 5px;
}

.last-lesson {
  text-decoration: none;
}

@media (max-width: 640px) {
  .section-title {
    font-size: 14px;
  }

  .stat-card {
    padding: 13px;
    border-radius: 16px;
  }

  .stat-icon {
    width: 32px;
    height: 32px;
    font-size: 17px;
  }

  .stat-name {
    font-size: 10px;
    margin-top: 10px;
  }

  .stat-desc {
    font-size: 9px;
  }
}

@media (max-width: 360px) {
  .stat-card {
    padding: 10px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    transition-duration: 0.01ms !important;
  }
}
</style>
