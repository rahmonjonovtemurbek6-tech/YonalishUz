<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { refreshNotifications, store, toggleDarkMode } from './store'
import SplashScreen from './components/SplashScreen.vue'
import SidebarNav from './components/SidebarNav.vue'
import BottomNav from './components/BottomNav.vue'
import NotificationsDrawer from './components/NotificationsDrawer.vue'
import AppLogo from './components/AppLogo.vue'
import Avatar from './components/Avatar.vue'
import Icon from './components/Icon.vue'

const route = useRoute()
const router = useRouter()

const splashVisible = ref(true)
const notifOpen = ref(false)
const search = ref('')
const online = ref(navigator.onLine)
const main = ref(null)
function updateOnline() { online.value = navigator.onLine }
function findCourses() { router.push({ path: '/courses', query: { q: search.value.trim() } }) }
watch(() => route.fullPath, () => { main.value?.scrollTo({ top: 0 }); notifOpen.value = false })
onMounted(() => { window.addEventListener('online', updateOnline); window.addEventListener('offline', updateOnline) })
onUnmounted(() => { window.removeEventListener('online', updateOnline); window.removeEventListener('offline', updateOnline) })

onMounted(() => {
  setTimeout(() => {
    splashVisible.value = false
  }, 1500)
})

const isGuestPage = computed(() => Boolean(route.meta?.guestOnly))
const isAdmin = computed(() => Boolean(store.user?.is_staff || store.user?.is_superuser))

function openNotifications() {
  refreshNotifications()
  notifOpen.value = true
}
</script>

<template>
  <div class="min-h-dvh bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 font-sans">
    <!-- Dastlabki Splash ekran -->
    <Transition name="fade">
      <div v-if="splashVisible" class="fixed inset-0 z-50 flex">
        <SplashScreen />
      </div>
    </Transition>

    <!-- Toast xabarlar -->
    <Transition name="fade">
      <div
        v-if="store.toast"
        class="fixed top-4 right-4 z-50 max-w-sm px-4 py-3 rounded-2xl shadow-lg border text-sm font-medium flex items-center gap-2.5 no-print"
        :class="store.toast.type === 'error'
          ? 'bg-red-600 text-white border-red-500'
          : 'bg-slate-900 dark:bg-white text-white dark:text-slate-900 border-slate-800 dark:border-slate-200'"
      >
        <span>{{ store.toast.type === 'error' ? '⚠️' : '✅' }}</span>
        <span>{{ store.toast.message }}</span>
      </div>
    </Transition>

    <!-- Kirish / Ro'yxatdan o'tish sahifalari -->
    <router-view v-if="isGuestPage" />

    <!-- Asosiy himoyalangan ilova qobig'i -->
    <div v-else class="flex min-h-dvh">
      <SidebarNav />

      <div class="flex-1 flex flex-col min-w-0 h-dvh h-[100svh]">
        <!-- Yuqori panel -->
        <header class="app-header h-14 sm:h-16 shrink-0 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-3 sm:px-6 flex items-center justify-between gap-2 sm:gap-3 no-print">
          <div class="flex items-center gap-2.5 md:hidden">
            <button @click="router.push('/')" class="flex items-center gap-2">
              <span class="w-8 h-8 rounded-xl bg-brand text-white flex items-center justify-center">
                <AppLogo :size="18" />
              </span>
              <span class="font-bold text-slate-900 dark:text-white">Yoʻnalish<span class="text-emerald-500">Uz</span></span>
            </button>
          </div>

          <!-- Tezkor havolalar (Planshet/Desktop/Mobil) -->
          <div class="hidden md:flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
            <span class="px-2.5 py-1 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 font-semibold">
              ⚡ {{ store.user?.xp || 0 }} XP
            </span>
            <span class="px-2.5 py-1 rounded-full bg-orange-50 dark:bg-orange-950/50 text-orange-600 dark:text-orange-300 font-semibold">
              🔥 {{ store.user?.streak_days || 0 }} kunlik seriya
            </span>
          </div>

          <form @submit.prevent="findCourses" class="hidden lg:flex items-center gap-2 bg-slate-100 dark:bg-slate-800 rounded-xl px-3 py-2 ml-auto">
            <Icon name="search" :size="18" />
            <input v-model="search" aria-label="Kurs qidirish" placeholder="Kurs qidirish..." class="w-40 outline-none bg-transparent text-sm" />
          </form>
          <div class="flex items-center gap-2 sm:gap-3 ml-auto">
            <button
              @click="router.push('/activity')"
              class="md:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Faollik"
              title="Faollik"
            >
              <Icon name="activity" :size="20" />
            </button>

            <button
              @click="router.push('/rating')"
              class="md:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Reyting"
              title="Reyting"
            >
              <Icon name="trophy" :size="20" />
            </button>

            <button
              v-if="isAdmin"
              @click="router.push('/admin')"
              class="md:hidden p-2 rounded-xl text-brand hover:bg-indigo-50 dark:hover:bg-indigo-950/50"
              aria-label="Admin panel"
              title="Admin panel"
            >
              <Icon name="shield" :size="20" />
            </button>

            <button
              @click="toggleDarkMode"
              class="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              :aria-label="store.darkMode ? 'Yorugʻ rejim' : 'Tungi rejim'"
              :title="store.darkMode ? 'Yorugʻ rejim' : 'Tungi rejim'"
            >
              <Icon :name="store.darkMode ? 'sun' : 'moon'" :size="20" />
            </button>

            <button
              @click="openNotifications"
              class="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              aria-label="Bildirishnomalar"
              title="Bildirishnomalar"
            >
              <Icon name="bell" :size="20" />
              <span
                v-if="store.unreadCount > 0"
                class="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center"
              >
                {{ store.unreadCount > 9 ? '9+' : store.unreadCount }}
              </span>
            </button>

            <button
              v-if="store.user"
              @click="router.push('/profile')"
              class="hidden sm:flex items-center gap-2 pl-1 pr-2 py-1 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 transition"
            >
              <Avatar :name="store.user.name" :src="store.user.avatar" :size="32" />
              <span class="text-sm font-medium text-slate-700 dark:text-slate-200 max-w-[120px] truncate">
                {{ store.user.first_name || store.user.name }}
              </span>
            </button>
          </div>
        </header>

        <!-- Sahifa kontenti -->
        <div v-if="!online" role="status" class="bg-amber-100 text-amber-900 text-center text-xs p-2">Internet aloqasi yoʻq. Ulanishni tekshiring.</div>
        <main ref="main" class="app-main flex-1 overflow-y-auto">
          <div class="w-full max-w-6xl mx-auto p-3 sm:p-6 lg:p-8 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:pb-6">
            <router-view v-slot="{ Component }">
              <Transition name="fade" mode="out-in">
                <component :is="Component" />
              </Transition>
            </router-view>
          </div>
        </main>

        <BottomNav />
      </div>
    </div>

    <NotificationsDrawer :open="notifOpen" @close="notifOpen = false" />
  </div>
</template>
