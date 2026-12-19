<script setup>
import { computed } from 'vue'
import { mediaUrl } from '../api'

const props = defineProps({
  name: { type: String, default: '' },
  src: { type: String, default: '' },
  size: { type: Number, default: 40 },
  ring: { type: String, default: 'ring-white dark:ring-slate-800' },
})

const palette = [
  'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-200',
  'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-200',
  'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-200',
  'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200',
  'bg-sky-100 text-sky-700 dark:bg-sky-900/50 dark:text-sky-200',
  'bg-violet-100 text-violet-700 dark:bg-violet-900/50 dark:text-violet-200',
]

const resolvedSrc = computed(() => mediaUrl(props.src))
const safeName = computed(() => (props.name || '').trim() || '?')
const initials = computed(() => safeName.value.split(/\s+/).map(p => p[0]).join('').slice(0, 2).toUpperCase())
const color = computed(() => palette[safeName.value.length % palette.length])
</script>

<template>
  <img
    v-if="resolvedSrc"
    :src="resolvedSrc"
    :alt="name"
    class="rounded-full object-cover ring-2 shrink-0"
    :class="ring"
    :style="{ width: size + 'px', height: size + 'px' }"
  />
  <div
    v-else
    class="rounded-full ring-2 flex items-center justify-center font-semibold shrink-0 select-none"
    :class="[color, ring]"
    :style="{ width: size + 'px', height: size + 'px', fontSize: Math.round(size * 0.36) + 'px' }"
  >
    {{ initials }}
  </div>
</template>
