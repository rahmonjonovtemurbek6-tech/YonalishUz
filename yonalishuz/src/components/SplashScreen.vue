<script setup>
// YoʻnalishUz - Pro Motion Splash Screen (Vue 3 + Tailwind CSS)
</script>

<template>
  <div class="splash relative flex-1 min-h-dvh min-h-[100svh] w-full overflow-hidden bg-gradient-to-br from-[#4F46E5] via-[#483fd4] to-[#312a9c] text-white flex flex-col items-center justify-center select-none px-4">
    
    <!-- Fondagi chuqurlik beruvchi doiralar -->
    <div class="bg-orb-1 absolute -top-40 -left-24 w-[420px] h-[420px] rounded-full bg-white/[0.04]"></div>
    <div class="bg-orb-2 absolute -top-16 left-1/3 w-[380px] h-[380px] rounded-full border border-white/15"></div>
    <div class="bg-orb-3 absolute -bottom-40 -left-32 w-[360px] h-[360px] rounded-full bg-white/[0.06]"></div>
    <div class="bg-orb-1 absolute -bottom-52 left-10 w-[380px] h-[380px] rounded-full bg-white/[0.05]"></div>
    <div class="bg-orb-2 absolute bottom-24 -right-40 w-[300px] h-[300px] rounded-full border border-white/10"></div>

    <!-- Markaziy Logo Konteyneri -->
    <div class="logo-stage relative flex items-center justify-center">
      <!-- Orqa fondagi yumshoq nur -->
      <div class="ambient-glow absolute w-32 h-32 rounded-full bg-[#10B981]/30 blur-2xl"></div>

      <!-- overflow-visible: chiziqlar uzoqdan uchib kelishi uchun muhim! -->
      <svg class="logo relative w-36 h-36 overflow-visible drop-shadow-[0_12px_24px_rgba(0,0,0,0.22)]" viewBox="0 0 100 100" fill="none" stroke-linecap="round" stroke-linejoin="round">
        
        <!-- 1. IKKI TOMONDAN UCHIB KELUVCHI CHIZIQLAR (Romb qavslari) -->
        <path 
          class="bracket-left" 
          d="M30 38 18 50l12 12" 
          stroke="#a5a1f5" 
          stroke-width="7" 
        />
        <path 
          class="bracket-right" 
          d="M70 38l12 12-12 12" 
          stroke="#a5a1f5" 
          stroke-width="7" 
        />

        <!-- 2. MARKAZDAN 4 TOMONGA OTILUVCHI STRELKALAR -->
        <g stroke="#fff" stroke-width="5">
          <!-- Markazdan burchaklarga chiziladi -->
          <path class="ray" d="M50 50 L22 22" />
          <path class="ray" d="M50 50 L78 22" />
          <path class="ray" d="M50 50 L22 78" />
          <path class="ray" d="M50 50 L78 78" />

          <!-- 4 ta strelka uchi (pop-out) -->
          <path class="head head-tl" d="M22 36V22h14" />
          <path class="head head-tr" d="M64 22h14v14" />
          <path class="head head-bl" d="M22 64v14h14" />
          <path class="head head-br" d="M78 64v14H64" />
        </g>

        <!-- 3. BITIRUVCHI QALPOQCHASI -->
        <g class="cap">
          <path d="M50 14 34 22l16 8 16-8z" fill="#fff" />
          <path d="M40 26v7c0 3 4.5 5 10 5s10-2 10-5v-7l-10 5z" fill="#fff" />
          <!-- Zümrad (Emerald) rangli popuk -->
          <g class="tassel">
            <path d="M63 23v8" stroke="#10B981" stroke-width="2.5" />
            <circle cx="63" cy="31.5" r="1.8" fill="#10B981" />
          </g>
        </g>
      </svg>
    </div>

    <!-- Nom va Shior -->
    <div class="text-center mt-5 overflow-hidden px-4">
      <h1 class="title text-[36px] font-bold tracking-tight">
        Yoʻnalish<span class="text-[#34d399]">Uz</span>
      </h1>
    </div>
    <p class="subtitle mt-1 text-[15px] font-medium text-white/80 tracking-wide">
      IT sohangizga yoʻl
    </p>

    <!-- Pastki zamonaviy yuklanish chizig'i -->
    <div class="loading-wrapper absolute bottom-16 flex flex-col items-center gap-2.5">
      <div class="w-40 h-1 bg-white/15 rounded-full overflow-hidden backdrop-blur-sm">
        <div class="loading-bar h-full bg-gradient-to-r from-[#10B981] via-[#6ee7b7] to-[#a5a1f5] rounded-full"></div>
      </div>
      <p class="text-[11px] font-semibold tracking-[0.2em] uppercase text-white/70">Yuklanmoqda…</p>
    </div>

  </div>
</template>

<style scoped>
/* =========================================================
   1. IKKI TOMONDAN UCHIB KELUVCHI CHIZIQLAR (Asosiy effekt)
   ========================================================= */
.bracket-left {
  opacity: 0;
  /* Uzoq chapdan (-130px) kelib, biroz o'tib (4px) va joyiga qaytadi */
  animation: flyFromLeft 0.75s cubic-bezier(0.22, 1.28, 0.36, 1) 0.15s forwards;
}

.bracket-right {
  opacity: 0;
  /* Uzoq o'ngdan (+130px) kelib, biroz o'tib (-4px) va joyiga qaytadi */
  animation: flyFromRight 0.75s cubic-bezier(0.22, 1.28, 0.36, 1) 0.15s forwards;
}

@keyframes flyFromLeft {
  0% {
    opacity: 0;
    transform: translateX(-130px) scaleX(1.25);
  }
  70% {
    opacity: 1;
    transform: translateX(5px) scaleX(0.95);
  }
  100% {
    opacity: 1;
    transform: translateX(0) scaleX(1);
  }
}

@keyframes flyFromRight {
  0% {
    opacity: 0;
    transform: translateX(130px) scaleX(1.25);
  }
  70% {
    opacity: 1;
    transform: translateX(-5px) scaleX(0.95);
  }
  100% {
    opacity: 1;
    transform: translateX(0) scaleX(1);
  }
}

/* =========================================================
   2. MARKAZDAN 4 TOMONGA CHIZILUVCHI STRELKALAR
   ========================================================= */
.ray {
  stroke-dasharray: 42;
  stroke-dashoffset: 42;
  /* Romb chiziqlari kelib urilishi bilan (0.55s) markazdan otiladi */
  animation: shootRay 0.45s cubic-bezier(0.16, 1, 0.3, 1) 0.55s forwards;
}

@keyframes shootRay {
  to {
    stroke-dashoffset: 0;
  }
}

/* Strelka uchlari burchaklarda ochiladi */
.head {
  opacity: 0;
  transform: scale(0.4);
  animation: popHead 0.35s cubic-bezier(0.34, 1.56, 0.64, 1) 0.82s forwards;
}
.head-tl { transform-origin: 22px 22px; }
.head-tr { transform-origin: 78px 22px; }
.head-bl { transform-origin: 22px 78px; }
.head-br { transform-origin: 78px 78px; }

@keyframes popHead {
  to {
    opacity: 1;
    transform: scale(1);
  }
}

/* =========================================================
   3. BITIRUVCHI QALPOQCHASI (Tepadan tushib sakrashi)
   ========================================================= */
.cap {
  opacity: 0;
  transform-origin: 50px 25px;
  animation: capDropBounce 0.7s cubic-bezier(0.34, 1.56, 0.64, 1) 0.95s forwards;
}

@keyframes capDropBounce {
  0% {
    opacity: 0;
    transform: translateY(-35px) rotate(-12deg) scale(0.7);
  }
  65% {
    opacity: 1;
    transform: translateY(3px) rotate(3deg) scale(1.04);
  }
  100% {
    opacity: 1;
    transform: translateY(0) rotate(0deg) scale(1);
  }
}

/* Popuk tebranishi */
.tassel {
  transform-origin: 63px 23px;
  animation: tasselSwing 2.4s ease-in-out 1.6s infinite alternate;
}

@keyframes tasselSwing {
  0% { transform: rotate(-7deg); }
  100% { transform: rotate(9deg); }
}

/* Butun logoning mayin "nafas olishi" (animatsiya tugagach) */
.logo-stage {
  animation: stageFloat 3.6s ease-in-out 1.7s infinite alternate;
}

@keyframes stageFloat {
  0% { transform: translateY(0); }
  100% { transform: translateY(-6px); }
}

.ambient-glow {
  opacity: 0;
  animation: glowActivate 1s ease-out 0.6s forwards, glowBreathe 3s ease-in-out 1.6s infinite alternate;
}

@keyframes glowActivate {
  to { opacity: 0.7; }
}
@keyframes glowBreathe {
  0% { transform: scale(0.9); opacity: 0.5; }
  100% { transform: scale(1.2); opacity: 0.9; }
}

/* =========================================================
   4. MATNLAR VA YUKLANISH INDIKATORI
   ========================================================= */
.title {
  opacity: 0;
  transform: translateY(100%);
  animation: slideUpMask 0.65s cubic-bezier(0.16, 1, 0.3, 1) 1.15s forwards;
}

.subtitle {
  opacity: 0;
  filter: blur(5px);
  transform: translateY(10px);
  animation: subtitleReveal 0.6s ease-out 1.35s forwards;
}

@keyframes slideUpMask {
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes subtitleReveal {
  to {
    opacity: 1;
    filter: blur(0);
    transform: translateY(0);
  }
}

.loading-wrapper {
  opacity: 0;
  animation: fadeIn 0.5s ease-out 1.5s forwards;
}

@keyframes fadeIn {
  to { opacity: 1; }
}

.loading-bar {
  width: 45%;
  animation: progressSweep 1.3s cubic-bezier(0.4, 0, 0.2, 1) infinite;
}

@keyframes progressSweep {
  0% { transform: translateX(-110%); }
  100% { transform: translateX(240%); }
}

/* =========================================================
   5. FONDAGI DOIRALAR HARAKATI
   ========================================================= */
.bg-orb-1 { animation: orbDrift 10s ease-in-out infinite alternate; }
.bg-orb-2 { animation: orbDrift 14s ease-in-out infinite alternate-reverse; }
.bg-orb-3 { animation: orbPulse 9s ease-in-out infinite; }

@keyframes orbDrift {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(20px, -25px) scale(1.05); }
}

@keyframes orbPulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.08); }
}

/* Accessibility (Harakat cheklangan rejim uchun) */
@media (prefers-reduced-motion: reduce) {
  .splash * {
    animation-duration: 0.01ms !important;
    animation-delay: 0s !important;
    animation-iteration-count: 1 !important;
    filter: none !important;
  }
}
</style>
