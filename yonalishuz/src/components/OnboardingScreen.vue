<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AppLogo from './AppLogo.vue'

const router = useRouter()

const slides = [
  {
    emoji: '🧭',
    title: 'Oʻzingizga mos yoʻnalishni tanlang',
    text: 'Dasturlash, tillar, dizayn, biznes va fan sohalarida zamonaviy kurslarni oʻrganing.',
  },
  {
    emoji: '🎓',
    title: 'Video darslar va amaliy testlar',
    text: 'Video va matnli darslar, PDF qoʻllanmalar hamda 5 xil turdagi interaktiv mashqlar bilan bilimingizni mustahkamlang.',
  },
  {
    emoji: '🏆',
    title: 'XP toʻplang va sertifikat oling',
    text: 'Kundalik oʻqish seriyasini saqlang, reytingda yuqoriga koʻtariling va kurs yakunida sertifikatga ega boʻling.',
  },
]

const index = ref(0)

function finish() {
  localStorage.setItem('yonalishuz_onboarded', '1')
  router.push('/login')
}

function next() {
  if (index.value < slides.length - 1) index.value++
  else finish()
}
</script>

<template>
  <div class="min-h-dvh min-h-[100svh] bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-3 sm:p-4 overflow-y-auto">
    <div class="w-full max-w-md bg-white dark:bg-slate-900 rounded-3xl shadow-xl border border-slate-100 dark:border-slate-800 p-7 flex flex-col min-h-[560px]">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2 text-brand font-bold">
          <AppLogo :size="24" />
          <span class="text-slate-900 dark:text-white">YoʻnalishUz</span>
        </div>
        <button class="text-sm font-medium text-slate-400 hover:text-slate-600 dark:hover:text-slate-200" @click="finish">
          Oʻtkazib yuborish
        </button>
      </div>

      <div class="flex-1 flex flex-col items-center justify-center text-center py-6">
        <div class="w-44 h-44 rounded-full bg-indigo-50 dark:bg-indigo-950/60 flex items-center justify-center text-7xl shadow-inner">
          {{ slides[index].emoji }}
        </div>
        <h2 class="mt-8 text-2xl font-bold text-slate-900 dark:text-white leading-snug">
          {{ slides[index].title }}
        </h2>
        <p class="mt-3 text-sm text-slate-600 dark:text-slate-400 leading-relaxed max-w-xs">
          {{ slides[index].text }}
        </p>

        <div class="flex gap-2 mt-7">
          <button
            v-for="(s, i) in slides"
            :key="i"
            @click="index = i"
            class="h-2 rounded-full transition-all"
            :class="i === index ? 'w-7 bg-brand' : 'w-2 bg-slate-200 dark:bg-slate-700'"
            :aria-label="`${i + 1}-slayd`"
          ></button>
        </div>
      </div>

      <button
        @click="next"
        class="w-full h-12 rounded-xl bg-brand hover:bg-brand-dark text-white font-semibold flex items-center justify-center gap-2 transition shadow-md shadow-indigo-500/20"
      >
        {{ index === slides.length - 1 ? 'Boshlash' : 'Keyingisi' }}
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M5 12h14M13 6l6 6-6 6" />
        </svg>
      </button>
    </div>
  </div>
</template>
