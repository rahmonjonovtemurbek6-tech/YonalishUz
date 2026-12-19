<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const items = computed(() => {
  return [
    { path: '/', label: 'Asosiy', icon: 'home' },
    { path: '/courses', label: 'Kurslar', icon: 'courses' },
    { path: '/career-path', label: 'Yoʻnalish', icon: 'route' },
    { path: '/exercises', label: 'Mashqlar', icon: 'clipboard' },
    { path: '/profile', label: 'Profil', icon: 'user' },
  ]
})

function isActive(item) {
  if (item.path === '/') return route.path === '/'
  return route.path === item.path || route.path.startsWith(item.path + '/')
}
</script>

<template>
  <nav
    class="md:hidden shrink-0 bg-white/95 dark:bg-slate-900/95 backdrop-blur border-t border-slate-200 dark:border-slate-800 grid pt-1.5 pb-[calc(0.45rem+env(safe-area-inset-bottom))] px-1 no-print"
    :style="{ gridTemplateColumns: `repeat(${items.length}, minmax(0, 1fr))` }"
  >
    <button
      v-for="it in items"
      :key="it.path"
      @click="router.push(it.path)"
      :aria-current="isActive(it) ? 'page' : undefined"
      class="min-w-0 flex flex-col items-center justify-center gap-0.5 text-[9px] sm:text-[11px] transition-colors py-1"
      :class="isActive(it) ? 'text-brand dark:text-indigo-400 font-semibold' : 'text-slate-500 dark:text-slate-400'"
    >
      <Icon
        :name="it.icon"
        :size="20"
        :stroke="isActive(it) ? 2.2 : 1.7"
      />
      <span class="w-full truncate px-0.5 text-center">{{ it.label }}</span>
    </button>
  </nav>
</template>
