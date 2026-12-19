<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AppLogo from './AppLogo.vue'
import {
  confirmPasswordResetApi,
  confirmTelegramLoginCode,
  loginApi,
  requestPasswordResetApi,
  requestTelegramLoginCode,
} from '../api'
import { refreshNotifications, setSession, showToast } from '../store'

const router = useRouter()

const email = ref('')
const password = ref('')
const showPass = ref(false)
const error = ref('')
const loading = ref(false)
const telegramPhone = ref('')
const telegramCode = ref('')
const telegramLoginStep = ref(1)
const telegramLoginMessage = ref('')
const telegramLoginError = ref('')
const telegramLoginLoading = ref(false)

// Parolni tiklash oynasi holati
const resetOpen = ref(false)
const resetStep = ref(1)
const resetEmail = ref('')
const resetPhone = ref('')
const resetMode = ref('email') // 'email' | 'phone'
const resetCode = ref('')
const resetNewPassword = ref('')
const resetMsg = ref('')
const resetErr = ref('')
const resetLoading = ref(false)

async function login() {
  error.value = ''
  loading.value = true
  try {
    const data = await loginApi({ email: email.value, password: password.value })
    setSession(data)
    await refreshNotifications()
    showToast('Xush kelibsiz!')
    router.push('/')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function requestTelegramCode() {
  telegramLoginError.value = ''
  telegramLoginLoading.value = true
  try {
    const result = await requestTelegramLoginCode({ phone: telegramPhone.value })
    telegramLoginMessage.value = result.detail
    telegramLoginStep.value = 2
  } catch (e) {
    telegramLoginError.value = e.message
  } finally {
    telegramLoginLoading.value = false
  }
}

async function loginWithTelegramCode() {
  telegramLoginError.value = ''
  telegramLoginLoading.value = true
  try {
    const session = await confirmTelegramLoginCode({
      phone: telegramPhone.value,
      code: telegramCode.value,
    })
    setSession(session)
    await refreshNotifications()
    showToast('Telegram kodi orqali muvaffaqiyatli kirdingiz.')
    await router.push('/')
  } catch (e) {
    telegramLoginError.value = e.message
  } finally {
    telegramLoginLoading.value = false
  }
}

async function sendResetCode() {
  resetErr.value = ''
  resetMsg.value = ''
  resetLoading.value = true
  try {
    const res = await requestPasswordResetApi(
      resetMode.value === 'email' ? { email: resetEmail.value } : { phone: resetPhone.value },
    )
    resetMsg.value = res.detail
    resetStep.value = 2
  } catch (e) {
    resetErr.value = e.message
  } finally {
    resetLoading.value = false
  }
}

async function confirmReset() {
  resetErr.value = ''
  resetLoading.value = true
  try {
    const res = await confirmPasswordResetApi({
      ...(resetMode.value === 'email' ? { email: resetEmail.value } : { phone: resetPhone.value }),
      code: resetCode.value,
      new_password: resetNewPassword.value,
    })
    showToast(res.detail)
    resetOpen.value = false
    resetStep.value = 1
    if (resetMode.value === 'email') email.value = resetEmail.value
  } catch (e) {
    resetErr.value = e.message
  } finally {
    resetLoading.value = false
  }
}
</script>

<template>
  <div class="min-h-dvh min-h-[100svh] bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-3 sm:p-4 overflow-y-auto">
    <div class="w-full max-w-md bg-white dark:bg-slate-900 rounded-3xl shadow-xl border border-slate-100 dark:border-slate-800 overflow-hidden">
      <header class="flex items-center px-5 h-14 border-b border-slate-100 dark:border-slate-800">
        <button @click="router.push('/onboarding')" class="p-2 -ml-2 text-slate-600 dark:text-slate-300 hover:text-brand" aria-label="Orqaga">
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
        <h1 class="text-2xl font-bold text-slate-900 dark:text-white">Xush kelibsiz</h1>
        <p class="text-slate-500 dark:text-slate-400 text-sm mt-1">
          Oʻqishni davom ettirish uchun tizimga kiring
        </p>

        <form class="mt-6 space-y-4" @submit.prevent="login">
          <label class="block">
            <span class="text-sm font-medium text-slate-700 dark:text-slate-300">Email yoki username</span>
            <div class="mt-1.5 flex items-center gap-2.5 h-12 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 focus-within:border-brand focus-within:ring-2 focus-within:ring-brand/20">
              <svg class="text-slate-400 shrink-0" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="5" width="18" height="14" rx="2" />
                <path d="m3 7 9 6 9-6" />
              </svg>
              <input
                v-model="email"
                type="text"
                required
                placeholder="example@gmail.com"
                class="flex-1 outline-none text-sm bg-transparent text-slate-900 dark:text-white"
              />
            </div>
          </label>

          <label class="block">
            <span class="text-sm font-medium text-slate-700 dark:text-slate-300">Parol</span>
            <div class="mt-1.5 flex items-center gap-2.5 h-12 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 focus-within:border-brand focus-within:ring-2 focus-within:ring-brand/20">
              <svg class="text-slate-400 shrink-0" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="5" y="11" width="14" height="10" rx="2" />
                <path d="M8 11V7a4 4 0 0 1 8 0v4" />
              </svg>
              <input
                v-model="password"
                :type="showPass ? 'text' : 'password'"
                required
                placeholder="••••••••"
                class="flex-1 outline-none text-sm bg-transparent text-slate-900 dark:text-white"
              />
              <button type="button" @click="showPass = !showPass" class="text-slate-400 hover:text-slate-600" aria-label="Parolni ko'rsatish">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </button>
            </div>
            <div class="flex justify-end mt-2">
              <button type="button" @click="resetOpen = true; resetEmail = email" class="text-xs font-medium text-brand hover:underline">
                Parolni unutdingizmi?
              </button>
            </div>
          </label>

          <div v-if="error" class="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-xs text-red-600 dark:text-red-300 whitespace-pre-line">
            {{ error }}
          </div>

          <button
            :disabled="loading"
            class="w-full h-12 rounded-xl bg-brand hover:bg-brand-dark disabled:opacity-60 text-white font-semibold transition shadow-md shadow-indigo-500/20"
          >
            {{ loading ? 'Tekshirilmoqda…' : 'Kirish' }}
          </button>
        </form>

        <div class="mt-5 flex items-center gap-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          <span class="h-px flex-1 bg-slate-200 dark:bg-slate-700"></span>
          yoki
          <span class="h-px flex-1 bg-slate-200 dark:bg-slate-700"></span>
        </div>
        <section class="mt-4 rounded-2xl border border-sky-200 bg-sky-50/70 p-4 dark:border-sky-900 dark:bg-sky-950/30">
          <h2 class="text-sm font-bold text-slate-900 dark:text-white">Telegram kodi bilan kirish</h2>
          <p class="mt-1 text-xs text-slate-600 dark:text-slate-400">
            Telefon raqamingizni kiriting. Kod Telegram botga yuboriladi.
          </p>
          <form v-if="telegramLoginStep === 1" class="mt-3 space-y-3" @submit.prevent="requestTelegramCode">
            <input
              v-model="telegramPhone"
              type="tel"
              required
              autocomplete="tel"
              placeholder="+998 90 123 45 67"
              class="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none focus:border-brand dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <button
              :disabled="telegramLoginLoading"
              class="h-11 w-full rounded-xl bg-[#229ED9] text-sm font-semibold text-white transition hover:bg-[#1c8cc2] disabled:opacity-60"
            >
              {{ telegramLoginLoading ? 'Yuborilmoqda…' : 'Telegramga kod yuborish' }}
            </button>
          </form>
          <form v-else class="mt-3 space-y-3" @submit.prevent="loginWithTelegramCode">
            <p class="text-xs text-emerald-700 dark:text-emerald-300">{{ telegramLoginMessage }}</p>
            <input
              v-model="telegramCode"
              type="text"
              required
              maxlength="6"
              inputmode="numeric"
              autocomplete="one-time-code"
              placeholder="6 xonali kod"
              class="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none focus:border-brand dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <p v-if="telegramLoginError" class="text-xs text-red-500">{{ telegramLoginError }}</p>
            <div class="flex gap-2">
              <button
                type="button"
                @click="telegramLoginStep = 1; telegramLoginError = ''; telegramCode = ''"
                class="h-11 flex-1 rounded-xl border border-slate-200 text-sm font-medium dark:border-slate-700"
              >
                Orqaga
              </button>
              <button
                :disabled="telegramLoginLoading"
                class="h-11 flex-1 rounded-xl bg-[#229ED9] text-sm font-semibold text-white disabled:opacity-60"
              >
                {{ telegramLoginLoading ? 'Tekshirilmoqda…' : 'Tasdiqlash' }}
              </button>
            </div>
          </form>
          <p v-if="telegramLoginError && telegramLoginStep === 1" class="mt-2 text-xs text-red-500">
            {{ telegramLoginError }}
          </p>
        </section>

        <p class="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
          Akkauntingiz yoʻqmi?
          <button class="text-brand font-semibold hover:underline" @click="router.push('/register')">Roʻyxatdan oʻting</button>
        </p>
      </main>
    </div>

    <!-- Parolni tiklash modali -->
    <div v-if="resetOpen" class="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div class="w-full max-w-md bg-white dark:bg-slate-900 rounded-2xl p-6 shadow-2xl border border-slate-200 dark:border-slate-800 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="text-lg font-bold text-slate-900 dark:text-white">Parolni tiklash</h2>
          <button @click="resetOpen = false; resetStep = 1" class="text-slate-400 hover:text-slate-600 text-lg">✕</button>
        </div>

        <form v-if="resetStep === 1" @submit.prevent="sendResetCode" class="space-y-4">
          <div class="grid grid-cols-2 gap-1 rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
            <button type="button" @click="resetMode = 'email'" :class="resetMode === 'email' ? 'bg-white dark:bg-slate-900 shadow text-brand' : 'text-slate-500'" class="h-9 rounded-lg text-xs font-semibold">Email</button>
            <button type="button" @click="resetMode = 'phone'" :class="resetMode === 'phone' ? 'bg-white dark:bg-slate-900 shadow text-brand' : 'text-slate-500'" class="h-9 rounded-lg text-xs font-semibold">Telefon</button>
          </div>
          <p class="text-xs text-slate-500 dark:text-slate-400">
            {{ resetMode === 'email' ? 'Roʻyxatdan oʻtgan email manzilingizni kiriting. Tasdiqlash kodi emailga yuboriladi.' : 'Roʻyxatdan oʻtgan telefon raqamingizni kiriting. Kod ulangan Telegram botga, bo‘lmasa SMS orqali yuboriladi.' }}
          </p>
          <input v-if="resetMode === 'email'" v-model="resetEmail" type="email" required placeholder="example@gmail.com" class="w-full h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white outline-none focus:border-brand" />
          <input v-else v-model="resetPhone" type="tel" required placeholder="+998901234567" class="w-full h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white outline-none focus:border-brand" />
          <p v-if="resetErr" class="text-xs text-red-500">{{ resetErr }}</p>
          <button :disabled="resetLoading" class="w-full h-11 rounded-xl bg-brand text-white text-sm font-semibold">
            {{ resetLoading ? 'Yuborilmoqda...' : 'Kod yuborish' }}
          </button>
        </form>

        <form v-else @submit.prevent="confirmReset" class="space-y-3">
          <p class="text-xs text-emerald-600 dark:text-emerald-400">{{ resetMsg }}</p>
          <input
            v-model="resetCode"
            type="text"
            required
            maxlength="6"
            placeholder="6 xonali kod"
            class="w-full h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white outline-none focus:border-brand"
          />
          <input
            v-model="resetNewPassword"
            type="password"
            required
            minlength="8"
            placeholder="Yangi parol (kamida 8 ta belgi)"
            class="w-full h-11 px-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white outline-none focus:border-brand"
          />
          <p v-if="resetErr" class="text-xs text-red-500">{{ resetErr }}</p>
          <div class="flex gap-2">
            <button type="button" @click="resetStep = 1" class="flex-1 h-11 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-medium">
              Orqaga
            </button>
            <button :disabled="resetLoading" class="flex-1 h-11 rounded-xl bg-brand text-white text-sm font-semibold">
              {{ resetLoading ? 'Saqlanmoqda...' : 'Parolni yangilash' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
