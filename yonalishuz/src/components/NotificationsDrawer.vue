<script setup>
import { readAllNotifications, readNotification, store } from '../store'

defineProps({ open: Boolean })
const emit = defineEmits(['close'])

function fmtDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString('uz-UZ', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return ''
  }
}

const badgeByType = {
  achievement: '🏆',
  course: '🎓',
  xp: '⚡',
  reminder: '⏰',
  info: '🔔',
}
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-50 flex justify-end bg-black/40 backdrop-blur-xs" @click.self="emit('close')">
  <div class="w-full max-w-sm bg-white dark:bg-slate-900 h-dvh h-[100svh] shadow-2xl border-l border-slate-200 dark:border-slate-800 flex flex-col">
      <div class="h-16 px-5 flex items-center justify-between border-b border-slate-100 dark:border-slate-800">
        <div>
          <h2 class="font-bold text-slate-900 dark:text-white">Bildirishnomalar</h2>
          <p class="text-xs text-slate-400">{{ store.unreadCount }} ta oʻqilmagan</p>
        </div>
        <div class="flex items-center gap-3">
          <button
            v-if="store.unreadCount > 0"
            @click="readAllNotifications"
            class="text-xs font-semibold text-brand hover:underline"
          >
            Barchasini oʻqish
          </button>
          <button @click="emit('close')" class="text-slate-400 hover:text-slate-700 dark:hover:text-white text-lg">✕</button>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto p-4 space-y-2.5">
        <div v-if="!store.notifications.length" class="text-center py-12 text-slate-400 text-sm">
          Hozircha bildirishnomalar yoʻq.
        </div>

        <button
          v-for="n in store.notifications"
          :key="n.id"
          @click="readNotification(n.id)"
          class="w-full text-left p-3.5 rounded-2xl border transition"
          :class="n.is_read
            ? 'bg-slate-50/70 dark:bg-slate-800/40 border-slate-100 dark:border-slate-800'
            : 'bg-indigo-50/70 dark:bg-indigo-950/40 border-indigo-200 dark:border-indigo-900'"
        >
          <div class="flex items-start gap-2.5">
            <span class="text-lg shrink-0">{{ badgeByType[n.notif_type] || '🔔' }}</span>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <p class="text-sm font-semibold text-slate-900 dark:text-white truncate">{{ n.title }}</p>
                <span v-if="!n.is_read" class="w-2 h-2 rounded-full bg-brand shrink-0"></span>
              </div>
              <p class="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">{{ n.message }}</p>
              <p class="text-[10px] text-slate-400 mt-1.5">{{ fmtDate(n.created_at) }}</p>
            </div>
          </div>
        </button>
      </div>
    </div>
  </div>
</template>
