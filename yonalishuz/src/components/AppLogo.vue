<script setup>
// Logotip: kesishgan strelkalar + bitiruvchi qalpoqchasi
defineProps({ size: { type: Number, default: 28 } })
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 64 64" fill="none" stroke="currentColor"
       stroke-width="4" stroke-linecap="round" stroke-linejoin="round">
    <path d="M12 52 52 12M52 52 12 12" />
    <path d="M12 22V12h10M42 12h10v10M12 42v10h10M52 42v10H42" />
    <path d="M32 6 20 12l12 6 12-6z" fill="currentColor" stroke-width="2" />
  </svg>
</template>
