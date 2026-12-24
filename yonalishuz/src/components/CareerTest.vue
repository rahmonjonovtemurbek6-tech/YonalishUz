<script setup>
import { onMounted, ref } from 'vue'
import { getCareerQuestions, saveCareerResult } from '../api'

const questions = ref([])
const answers = ref([])
const result = ref(null)
const error = ref('')
const busy = ref(false)
const names = { dev: 'Dasturlash', lang: 'Tillar', design: 'Dizayn', biz: 'Biznes', science: 'Fan va texnologiyalar', other: 'Boshqa sohalar' }

onMounted(async () => {
  try { questions.value = await getCareerQuestions() }
  catch (e) { error.value = e.message || 'Test yuklanmadi' }
})

async function send() {
  error.value = ''
  busy.value = true
  try { result.value = await saveCareerResult(answers.value) }
  catch (e) { error.value = e.message || 'Natija saqlanmadi' }
  finally { busy.value = false }
}

async function choose(code) {
  if (busy.value) return
  answers.value.push(code)
  if (answers.value.length === questions.value.length) await send()
}

function restart() {
  answers.value = []
  result.value = null
  error.value = ''
}
</script>

<template>
  <section v-if="questions.length || error" style="border: 1px solid #8884; border-radius: 16px; padding: 16px; margin: 16px 0">
    <h2 style="font-weight: 700; margin-bottom: 8px">Kasb tanlash testi</h2>
    <p v-if="error" role="alert">{{ error }}</p>

    <div v-if="result">
      <p>Sizga mos yoʻnalish: <b>{{ names[result.best_field] || result.best_field }}</b></p>
      <ul>
        <li v-for="c in result.recommended_courses" :key="c.id">• {{ c.nomi }}</li>
      </ul>
      <button type="button" style="margin-top: 8px; text-decoration: underline" @click="restart">Qayta topshirish</button>
    </div>

    <div v-else-if="answers.length < questions.length">
      <p style="margin-bottom: 8px">{{ answers.length + 1 }}/{{ questions.length }}. {{ questions[answers.length].question }}</p>
      <button v-for="o in questions[answers.length].options" :key="o.id" type="button" @click="choose(o.field_code)"
        style="display: block; width: 100%; text-align: left; border: 1px solid #8884; border-radius: 10px; padding: 10px; margin-bottom: 8px">
        {{ o.text }}
      </button>
    </div>

    <button v-else-if="!busy && questions.length" type="button" style="text-decoration: underline" @click="send">Qayta yuborish</button>
  </section>
</template>
