<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getExerciseMistakes } from '../api'

const router = useRouter()
const loading = ref(true)
const error = ref('')
const mistakes = ref([])

onMounted(async () => {
  try {
    mistakes.value = await getExerciseMistakes()
  } catch (e) {
    error.value = e.status === 404
      ? 'Xatolar API manzili backendda topilmadi. Django backendni qayta ishga tushiring va sahifani yangilang.'
      : e.message || 'Xatolarni yuklab boʻlmadi'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-5">
    <button @click="router.push('/exercises')" class="text-sm font-medium text-brand">← Mashqlarga qaytish</button>
    <header>
      <h1 class="text-2xl font-bold text-slate-900 dark:text-white">Xatolar ustida ishlash</h1>
      <p class="text-sm text-slate-500 mt-1">Notoʻgʻri javoblaringizni ko‘rib chiqing va testni qayta ishlab mustahkamlang.</p>
    </header>
    <div v-if="loading" class="p-6 rounded-2xl bg-white dark:bg-slate-900 animate-pulse">Yuklanmoqda...</div>
    <div v-else-if="error" class="p-4 rounded-2xl bg-red-50 text-red-700">{{ error }}</div>
    <div v-else-if="!mistakes.length" class="p-8 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-slate-500">
      Hozircha qayta koʻrib chiqiladigan xatolar yoʻq. Mashqlarni bajarganingizda xatolar shu yerda saqlanadi.
    </div>
    <article v-for="item in mistakes" :key="item.question_id" class="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="font-semibold text-slate-900 dark:text-white">{{ item.exercise_title }}</h2>
        <button @click="router.push(`/exercises/${item.exercise_id}`)" class="px-3 py-2 rounded-lg bg-indigo-50 dark:bg-indigo-950 text-brand text-xs font-semibold">Qayta ishlash →</button>
      </div>
      <p class="text-sm text-slate-700 dark:text-slate-300">{{ item.prompt }}</p>
      <p class="text-xs text-rose-600 dark:text-rose-400">Sizning javobingiz: {{ item.user_answer || 'Javob berilmagan' }}</p>
      <p class="text-xs text-emerald-700 dark:text-emerald-400">Toʻgʻri javob: {{ item.correct_answer }}</p>
      <p v-if="item.explanation" class="text-sm text-slate-500">{{ item.explanation }}</p>
    </article>
  </div>
</template>
