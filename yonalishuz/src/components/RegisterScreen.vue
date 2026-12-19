<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getTelegramBotInfo, registerApi } from '../api'
import { refreshNotifications, setSession, showToast } from '../store'
import AppLogo from './AppLogo.vue'

const router = useRouter()

const form = reactive({
  name: '',
  username: '',
  email: '',
  phone: '',
  password: '',
  agree: false,
})

const fields = [
  { key: 'name', label: 'Ism va familiya', type: 'text', placeholder: 'Sardor Alimov', required: true },
  { key: 'username', label: 'Username (ixtiyoriy)', type: 'text', placeholder: 'sardor_dev', required: false },
  { key: 'email', label: 'Email', type: 'email', placeholder: 'example@gmail.com', required: true },
  { key: 'phone', label: 'Telefon raqam', type: 'tel', placeholder: '+998 90 123 45 67', required: true },
  { key: 'password', label: 'Parol', type: 'password', placeholder: 'Kamida 8 ta belgi', required: true },
]

const error = ref('')
const loading = ref(false)
const telegramBotUrl = ref('')
const telegramBotConfigured = ref(false)

onMounted(async () => {
  try {
    const botInfo = await getTelegramBotInfo('register')
    telegramBotUrl.value = botInfo.url
    telegramBotConfigured.value = botInfo.configured
  } catch (e) {
    console.warn('Telegram bot information could not be loaded.', e)
  }
})

async function register() {
  error.value = ''
  if (!form.agree) {
    error.value = 'Davom etish uchun shartlarga rozilik bildiring.'
    return
  }
  loading.value = true
  try {
    const { agree, ...body } = form
    const data = await registerApi(body)
    setSession(data)
    await refreshNotifications()
    showToast('Roʻyxatdan oʻtish muvaffaqiyatli yakunlandi!')
    router.push('/')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-dvh min-h-[100svh] bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-3 sm:p-4 overflow-y-auto">
    <div class="w-full max-w-md bg-white dark:bg-slate-900 rounded-3xl shadow-xl border border-slate-100 dark:border-slate-800 overflow-hidden">
      <header class="flex items-center px-5 h-14 border-b border-slate-100 dark:border-slate-800">
        <button @click="router.push('/login')" class="p-2 -ml-2 text-slate-600 dark:text-slate-300 hover:text-brand" aria-label="Orqaga">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M19 12H5M11 6l-6 6 6 6" />
          </svg>
        </button>
        <div class="flex-1 flex justify-center items-center gap-2 text-brand font-bold mr-6">
          <AppLogo :size="22" />
          <span class="text-slate-900 dark:text-white">YoʻnalishUz</span>
        </div>
      </header>

      <main class="p-6 sm:p-8">
        <h1 class="text-2xl font-bold text-slate-900 dark:text-white">Akkaunt yaratish</h1>
        <p class="text-slate-500 dark:text-slate-400 text-sm mt-1">Onlayn taʼlim sayohatingizni bugun boshlang</p>

        <form class="mt-5 space-y-3.5" @submit.prevent="register">
          <label v-for="f in fields" :key="f.key" class="block">
            <span class="text-xs font-medium text-slate-700 dark:text-slate-300">{{ f.label }}</span>
            <input
              v-model="form[f.key]"
              :type="f.type"
              :required="f.required"
              :placeholder="f.placeholder"
              class="mt-1 w-full h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white outline-none focus:border-brand focus:ring-2 focus:ring-brand/20"
            />
          </label>

          <label class="flex items-center gap-2.5 text-xs text-slate-700 dark:text-slate-300 pt-1 cursor-pointer">
            <input v-model="form.agree" type="checkbox" class="w-4 h-4 accent-emerald-500 rounded" />
            Platforma foydalanish shartlariga roziman
          </label>

          <div v-if="error" class="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-xs text-red-600 dark:text-red-300 whitespace-pre-line">
            {{ error }}
          </div>

          <button
            :disabled="loading"
            class="w-full h-12 rounded-xl bg-brand hover:bg-brand-dark disabled:opacity-60 text-white font-semibold transition shadow-md shadow-indigo-500/20"
          >
            {{ loading ? 'Yaratilmoqda…' : 'Roʻyxatdan oʻtish' }}
          </button>
        </form>

        <div class="mt-4 flex items-center gap-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          <span class="h-px flex-1 bg-slate-200 dark:bg-slate-700"></span>
          yoki
          <span class="h-px flex-1 bg-slate-200 dark:bg-slate-700"></span>
        </div>
        <a
          v-if="telegramBotConfigured"
          :href="telegramBotUrl"
          target="_blank"
          rel="noopener noreferrer"
          class="mt-3 flex h-12 w-full items-center justify-center gap-2.5 rounded-xl bg-[#229ED9] text-sm font-bold text-white shadow-md shadow-sky-500/25 transition hover:bg-[#1c8cc2] active:scale-[.98]"
        >
          <svg class="h-6 w-6" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#fff"/><path fill="#229ED9" d="M5.4 11.9l11.2-4.3c.5-.2 1 .1.8.9l-1.9 9c-.1.6-.5.8-1 .5l-2.9-2.1-1.4 1.4c-.2.2-.3.3-.6.3l.2-3 5.4-4.9c.2-.2 0-.3-.4-.1l-6.7 4.2-2.9-.9c-.6-.2-.6-.6.1-.9z"/></svg> Telegram orqali roʻyxatdan oʻtish
        </a>
        <p v-if="telegramBotConfigured" class="mt-2 text-center text-xs text-slate-500 dark:text-slate-400">
          Botda telefon raqamingizni ulashing, ism-familiyangizni kiriting va kodni tasdiqlang.
        </p>
        <div v-else class="mt-3 flex h-12 w-full items-center justify-center gap-2.5 rounded-xl bg-slate-200 text-xs font-semibold text-slate-500 dark:bg-slate-800">
          <svg class="h-6 w-6" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#fff"/><path fill="#229ED9" d="M5.4 11.9l11.2-4.3c.5-.2 1 .1.8.9l-1.9 9c-.1.6-.5.8-1 .5l-2.9-2.1-1.4 1.4c-.2.2-.3.3-.6.3l.2-3 5.4-4.9c.2-.2 0-.3-.4-.1l-6.7 4.2-2.9-.9c-.6-.2-.6-.6.1-.9z"/></svg> Telegram bot sozlanmoqda
        </div>

        <p class="mt-5 text-center text-sm text-slate-500 dark:text-slate-400">
          Akkauntingiz bormi?
          <button class="text-brand font-semibold hover:underline" @click="router.push('/login')">Kirish</button>
        </p>
      </main>
    </div>
  </div>
</template>
