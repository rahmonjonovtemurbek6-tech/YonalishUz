<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { store } from '../store'
import AppLogo from './AppLogo.vue'
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const isAdmin = computed(() => Boolean(store.user?.is_staff || store.user?.is_superuser))

const navItems = computed(() => {
  const list = [
    { path: '/', name: 'home', label: 'Bosh sahifa', icon: 'home' },
    { path: '/fields', name: 'fields', label: 'Sohalar', icon: 'grid' },
    { path: '/courses', name: 'courses', label: 'Kurslar', icon: 'courses' },
    { path: '/career-path', name: 'career-path', label: 'Yoʻnalish testi', icon: 'grid' },
    { path: '/exercises', name: 'exercises', label: 'Mashqlar va testlar', icon: 'clipboard' },
    { path: '/activity', name: 'activity', label: 'Faollik va jadval', icon: 'activity' },
    { path: '/rating', name: 'rating', label: 'Reyting', icon: 'trophy' },
    { path: '/achievements', name: 'achievements', label: 'Yutuqlar', icon: 'award' },
    { path: '/profile', name: 'profile', label: 'Shaxsiy kabinet', icon: 'user' },
  ]
  if (isAdmin.value) {
    list.push({ path: '/admin', name: 'admin', label: 'Admin panel', icon: 'shield' })
  }
  return list
})

function isActive(item) {
  if (item.path === '/') return route.path === '/'
  return route.path === item.path || route.path.startsWith(item.path + '/')
}
</script>

<template>
  <aside class="hidden md:flex md:w-64 lg:w-72 shrink-0 flex-col bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 h-dvh sticky top-0 no-print">
    <div class="h-16 px-5 flex items-center gap-2.5 border-b border-slate-100 dark:border-slate-800">
      <div class="w-9 h-9 rounded-xl bg-brand text-white flex items-center justify-center shadow-sm shadow-indigo-500/30">
        <AppLogo :size="20" />
      </div>
      <div>
        <p class="font-bold text-slate-900 dark:text-white leading-tight">Yoʻnalish<span class="text-emerald-500">Uz</span></p>
        <p class="text-[11px] text-slate-400">Taʼlim platformasi</p>
      </div>
    </div>

    <nav class="flex-1 overflow-y-auto p-3 space-y-1">
      <button
        v-for="item in navItems"
        :key="item.path"
        @click="router.push(item.path)"
        class="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all text-left"
        :class="isActive(item)
          ? 'bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 font-semibold'
          : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-white'"
      >
        <Icon :name="item.icon" :size="19" />
        <span class="truncate">{{ item.label }}</span>
      </button>
    </nav>

    <!-- Foydalanuvchi XP kartasi -->
    <div v-if="store.user" class="p-3 border-t border-slate-100 dark:border-slate-800">
      <button
        @click="router.push('/profile')"
        class="w-full p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/70 hover:bg-slate-100 dark:hover:bg-slate-800 transition flex items-center gap-3 text-left"
      >
        <Avatar :name="store.user.name" :src="store.user.avatar" :size="40" />
        <div class="flex-1 min-w-0">
          <p class="text-sm font-semibold text-slate-900 dark:text-white truncate">{{ store.user.name }}</p>
          <p class="text-xs text-slate-500 dark:text-slate-400">
            {{ store.user.level || 1 }}-daraja • {{ store.user.xp || 0 }} XP
          </p>
        </div>
        <span class="text-xs font-bold text-orange-500 shrink-0">{{ store.user.streak_days || 0 }}🔥</span>
      </button>
    </div>
  </aside>
</template>
