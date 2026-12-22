<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { completeLesson, getLessonDetail, getLessonDiscussion, getLessonNote, logLessonStudyTime, markLessonVideoWatched, mediaUrl, postLessonDiscussion, saveLessonNote } from '../api'
import { refreshNotifications, setUser, showToast } from '../store'
import Icon from './Icon.vue'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const lesson = ref(null)
const completing = ref(false)
const completionBanner = ref(null)
const videoWatched = ref(false)
const markingVideo = ref(false)
const note = ref('')
const isBookmarked = ref(false)
const discussion = ref([])
const discussionMessage = ref('')
const savingNote = ref(false)
const postingQuestion = ref(false)
const videoError = ref('')

let studyTimer = null
let youtubePlayer = null

function embedVideoUrl(url) {
  if (!url) return ''
  if (url.includes('youtube.com/embed/')) return url
  let id = ''
  if (url.includes('youtu.be/')) id = url.split('youtu.be/')[1].split(/[?&]/)[0]
  else if (url.includes('watch?v=')) id = url.split('watch?v=')[1].split('&')[0]
  else if (url.includes('youtube.com/shorts/')) id = url.split('shorts/')[1].split(/[?&]/)[0]
  return id ? `https://www.youtube.com/embed/${id}` : url
}

async function loadLesson(id) {
  loading.value = true
  error.value = ''
  videoError.value = ''
  completionBanner.value = null
  try {
    lesson.value = await getLessonDetail(id)
    videoWatched.value = Boolean(lesson.value.video_watched)
    const [savedNote, posts] = await Promise.all([
      getLessonNote(id),
      getLessonDiscussion(id),
    ])
    note.value = savedNote.content
    isBookmarked.value = savedNote.is_bookmarked
    discussion.value = posts
  } catch (e) {
    error.value = e.message || 'Darsni yuklashda xatolik yuz berdi'
  } finally {
    loading.value = false
  }
}

async function saveNote() {
  if (!lesson.value || savingNote.value) return
  savingNote.value = true
  try {
    const saved = await saveLessonNote(lesson.value.id, {
      content: note.value,
      is_bookmarked: isBookmarked.value,
    })
    note.value = saved.content
    isBookmarked.value = saved.is_bookmarked
    showToast('Qayd saqlandi')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    savingNote.value = false
  }
}

async function sendDiscussionPost() {
  if (!lesson.value || !discussionMessage.value.trim() || postingQuestion.value) return
  postingQuestion.value = true
  try {
    const post = await postLessonDiscussion(lesson.value.id, { message: discussionMessage.value })
    discussion.value.push(post)
    discussionMessage.value = ''
    showToast('Savolingiz yuborildi')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    postingQuestion.value = false
  }
}

watch(
  () => route.params.id,
  newId => {
    if (newId) {
      youtubePlayer?.destroy?.()
      youtubePlayer = null
      loadLesson(newId)
    }
  }
)

onMounted(() => {
  loadLesson(route.params.id)
  loadYouTubeIframeApi()
  window.addEventListener('message', onVideoMessage)
  studyTimer = setInterval(() => {
    if (lesson.value?.id && !document.hidden) {
      logLessonStudyTime(lesson.value.id, 1).catch(() => {})
    }
  }, 60000)
})

onUnmounted(() => {
  clearInterval(studyTimer)
  youtubePlayer?.destroy?.()
  window.removeEventListener('message', onVideoMessage)
})

async function handleComplete() {
  if (!lesson.value || completing.value) return
  completing.value = true
  try {
    const res = await completeLesson(lesson.value.id)
    lesson.value.is_completed = true
    if (res.user) setUser(res.user)
    await refreshNotifications()
    completionBanner.value = res
    if (res.xp_awarded > 0) {
      showToast(`Dars tugatildi! +${res.xp_awarded} XP olindi`)
    } else {
      showToast('Dars tugatilgan deb belgilandi')
    }
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    completing.value = false
  }
}

const testsPassed = () => {
  if (!lesson.value?.exercises?.length) return !hasVideo()
  return lesson.value.exercises.every(exercise => exercise.best_percentage === 100)
}

const hasVideo = () => Boolean(lesson.value?.video_fayl_url || lesson.value?.video)

const canComplete = () => {
  if (!lesson.value) return false
  if (lesson.value.is_completed) return true
  if (hasVideo() && !videoWatched.value) return false
  return testsPassed()
}

async function markVideoAsWatched() {
  if (!lesson.value || markingVideo.value || videoWatched.value) return
  markingVideo.value = true
  try {
    await markLessonVideoWatched(lesson.value.id)
    videoWatched.value = true
    showToast('Video ko‘rildi — mashqlarni bajaring')
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    markingVideo.value = false
  }
}

function onHtmlVideoEnded() {
  markVideoAsWatched()
}

function onVideoMessage(event) {
  if (event.origin !== 'https://www.youtube.com') return
  let data = event.data
  if (typeof data === 'string') {
    try {
      data = JSON.parse(data)
    } catch {
      return
    }
  }
  if (data?.event === 'onStateChange' && data.info === 0) {
    markVideoAsWatched()
  }
  if (data?.event === 'infoDelivery' && data.info?.playerState === 0) {
    markVideoAsWatched()
  }
}

function getEmbedVideoUrl(url) {
  const base = embedVideoUrl(url)
  if (!base) return ''
  const separator = base.includes('?') ? '&' : '?'
  const origin = encodeURIComponent(window.location.origin)
  return `${base}${separator}enablejsapi=1&origin=${origin}`
}

function requestYouTubeEvents(event) {
  setupYouTubePlayer(event.target.id)
}

function setupYouTubePlayer(iframeId) {
  if (!iframeId || !window.YT?.Player) return
  youtubePlayer?.destroy?.()
  youtubePlayer = new window.YT.Player(iframeId, {
    events: {
      onStateChange(event) {
        if (event.data === window.YT.PlayerState.ENDED) {
          markVideoAsWatched()
        }
      },
    },
  })
}

function loadYouTubeIframeApi() {
  if (window.YT?.Player) return
  if (document.querySelector('script[data-youtube-iframe-api]')) return
  const script = document.createElement('script')
  script.src = 'https://www.youtube.com/iframe_api'
  script.dataset.youtubeIframeApi = 'true'
  document.head.appendChild(script)
  window.onYouTubeIframeAPIReady = () => {
    const iframe = document.querySelector('[data-youtube-player]')
    if (iframe) setupYouTubePlayer(iframe.id)
  }
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between gap-3">
      <button
        @click="router.push(lesson ? `/courses/${lesson.kurs}` : '/courses')"
        class="inline-flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-brand"
      >
        <Icon name="back" :size="18" />
        {{ lesson?.kurs_nomi || 'Kursga qaytish' }}
      </button>

      <span
        v-if="lesson?.is_completed"
        class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 text-xs font-semibold"
      >
        <Icon name="check" :size="14" :stroke="2.5" /> Tugatilgan
      </span>
    </div>

    <div v-if="loading" class="h-80 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 animate-pulse"></div>

    <div v-else-if="error" class="p-6 rounded-2xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-600 dark:text-red-300">
      {{ error }}
    </div>

    <template v-else-if="lesson">
      <div class="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-5 sm:p-7 space-y-6">
        <div>
          <p class="text-xs font-semibold text-brand dark:text-indigo-400">
            {{ lesson.kurs_nomi }} • {{ lesson.davomiyligi_min }} daqiqa • +{{ lesson.xp_reward }} XP
          </p>
          <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mt-1">{{ lesson.nomi }}</h1>
        </div>

        <!-- Video pleer -->
        <div v-if="lesson.video_fayl_url" class="rounded-2xl overflow-hidden bg-black aspect-video">
          <video
            :src="mediaUrl(lesson.video_fayl_url)"
            controls
            preload="metadata"
            class="w-full h-full"
            @ended="onHtmlVideoEnded"
            @error="videoError = 'Video yuklanmadi yoki format brauzer tomonidan qoʻllab-quvvatlanmadi. Administrator video faylini tekshirishi kerak.'"
          ></video>
        </div>
        <div v-else-if="lesson.video" class="rounded-2xl overflow-hidden bg-black aspect-video">
          <iframe
            :id="`youtube-player-${lesson.id}`"
            data-youtube-player
            :src="getEmbedVideoUrl(lesson.video)"
            class="w-full h-full"
            allowfullscreen
            allow="autoplay; encrypted-media; picture-in-picture"
            referrerpolicy="strict-origin-when-cross-origin"
            @load="requestYouTubeEvents"
          ></iframe>
        </div>
        <div v-else class="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 text-sm text-slate-500 dark:text-slate-400">
          Ushbu dars matn va qoʻshimcha materiallar koʻrinishida taqdim etilgan.
        </div>
        <p v-if="videoError" class="text-xs text-red-600 dark:text-red-400">
          {{ videoError }}
        </p>
        <p v-if="hasVideo()" class="text-xs" :class="videoWatched ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'">
          {{ videoWatched ? '✓ Video butunicha koʻrilgan.' : 'Videoni oxirigacha koʻrib chiqing — shu yerdan XP ochiladi.' }}
        </p>

        <!-- Matnli tushuntirish -->
        <div class="space-y-2">
          <h2 class="text-lg font-bold text-slate-900 dark:text-white">Dars matni</h2>
          <div class="text-sm sm:text-base text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-line">
            {{ lesson.matn || 'Dars matni hali kiritilmagan.' }}
          </div>
        </div>

        <!-- PDF va qo'shimcha fayllar -->
        <div v-if="lesson.pdf_material_url || lesson.qoshimcha_fayl_url" class="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
          <h2 class="text-sm font-bold text-slate-900 dark:text-white">Materiallar va fayllar</h2>
          <div class="flex flex-wrap gap-3">
            <a
              v-if="lesson.pdf_material_url"
              :href="mediaUrl(lesson.pdf_material_url)"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-900 text-xs font-semibold hover:opacity-90 transition"
            >
              <Icon name="file" :size="16" /> PDF materialni ochish / yuklab olish
            </a>
            <a
              v-if="lesson.qoshimcha_fayl_url"
              :href="mediaUrl(lesson.qoshimcha_fayl_url)"
              target="_blank"
              rel="noopener"
              class="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-50 dark:bg-indigo-950/50 text-brand dark:text-indigo-300 border border-indigo-200 dark:border-indigo-900 text-xs font-semibold hover:opacity-90 transition"
            >
              <Icon name="file" :size="16" /> Qoʻshimcha faylni yuklab olish
            </a>
          </div>
        </div>

        <section class="space-y-3 pt-4 border-t border-slate-100 dark:border-slate-800">
          <div class="flex items-center justify-between gap-3">
            <h2 class="text-sm font-bold text-slate-900 dark:text-white">Dars qaydlari</h2>
            <button
              @click="isBookmarked = !isBookmarked"
              class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold"
            >
              {{ isBookmarked ? '★ Saqlangan' : '☆ Saqlab qoʻyish' }}
            </button>
          </div>
          <textarea
            v-model="note"
            maxlength="5000"
            rows="4"
            placeholder="Muhim fikrlarni shu yerga yozib qoʻying..."
            class="w-full p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm resize-y"
          ></textarea>
          <button @click="saveNote" :disabled="savingNote" class="px-4 py-2.5 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-50">
            {{ savingNote ? 'Saqlanmoqda...' : 'Qaydni saqlash' }}
          </button>
        </section>

        <section class="space-y-3 pt-4 border-t border-slate-100 dark:border-slate-800">
          <h2 class="text-sm font-bold text-slate-900 dark:text-white">Savol-javob</h2>
          <div v-if="!discussion.length" class="text-xs text-slate-500">Hozircha savollar yoʻq. Birinchi boʻlib savol bering.</div>
          <article v-for="post in discussion" :key="post.id" class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
            <p class="text-xs font-semibold text-slate-800 dark:text-slate-100">{{ post.name }}</p>
            <p class="text-sm text-slate-600 dark:text-slate-300 mt-1 whitespace-pre-line">{{ post.message }}</p>
            <p class="text-[10px] text-slate-400 mt-1">{{ new Date(post.created_at).toLocaleString('uz-UZ') }}</p>
          </article>
          <form @submit.prevent="sendDiscussionPost" class="flex flex-col sm:flex-row gap-2">
            <textarea v-model="discussionMessage" maxlength="2000" rows="2" placeholder="Dars bo‘yicha savolingiz..." class="flex-1 p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm"></textarea>
            <button :disabled="postingQuestion || !discussionMessage.trim()" class="px-4 py-2.5 rounded-xl bg-brand text-white text-xs font-semibold disabled:opacity-50">
              {{ postingQuestion ? 'Yuborilmoqda...' : 'Yuborish' }}
            </button>
          </form>
        </section>

        <!-- Darsga oid testlar -->
        <div v-if="lesson.exercises?.length" class="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
          <h2 class="text-sm font-bold text-slate-900 dark:text-white">Dars boʻyicha mashq</h2>
          <p v-if="hasVideo() && !videoWatched" class="text-xs text-amber-600 dark:text-amber-400">
            Testlarni ochish uchun videoni oxirigacha koʻring.
          </p>
          <p v-if="lesson.exercises.some(ex => !ex.questions_count)" class="text-xs text-amber-600 dark:text-amber-400">
            Ayrim testlarga savol qoʻshilmagan, ular tayyor boʻlmaguncha ochilmaydi.
          </p>
          <p v-if="!testsPassed()" class="text-xs text-amber-600 dark:text-amber-400">
            XP olish uchun barcha mashqlarni 100% bajaring.
          </p>
          <p v-else class="text-xs text-emerald-600 dark:text-emerald-400">
            ✓ Mashqlar 100% bajarildi.
          </p>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="ex in lesson.exercises"
              :key="ex.id"
              :disabled="!ex.questions_count || (hasVideo() && !videoWatched)"
              @click="ex.questions_count && (videoWatched || !hasVideo())
                ? router.push(`/exercises/${ex.id}`)
                : ex.questions_count
                  ? showToast('Avval videoni oxirigacha koʻring.', 'error')
                  : showToast('Bu testga hali savol qoʻshilmagan.', 'error')"
              class="px-4 py-2.5 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-brand dark:text-indigo-300 text-xs font-semibold hover:bg-indigo-100 transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ !ex.questions_count ? '📝' : hasVideo() && !videoWatched ? '🔒' : '⚡' }} {{ ex.title }}
              <span v-if="ex.questions_count">({{ ex.questions_count }} savol)</span>
              <span v-else>(savolsiz)</span>
            </button>
          </div>
        </div>
        <div
          v-else-if="hasVideo() && videoWatched"
          class="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-xs text-amber-700 dark:text-amber-300"
        >
          Video koʻrildi, lekin bu darsga test biriktirilmagan. Administrator darsga test qoʻshmaguncha XP olib boʻlmaydi.
        </div>

        <!-- Tugatish natijasi xabari -->
        <div
          v-if="completionBanner"
          class="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900 space-y-1.5"
        >
          <p class="text-sm font-bold text-emerald-700 dark:text-emerald-300">
            Tabriklaymiz! Kurs jarayoni: {{ completionBanner.progress_percent }}%
          </p>
          <p v-if="completionBanner.xp_awarded > 0" class="text-xs text-emerald-600 dark:text-emerald-400">
            +{{ completionBanner.xp_awarded }} XP hisobingizga qoʻshildi.
          </p>
          <p v-if="completionBanner.certificate_code" class="text-xs font-semibold text-amber-600 dark:text-amber-300">
            🏆 Kurs 100% yakunlandi! Sertifikat kodi: {{ completionBanner.certificate_code }}
          </p>
          <div v-if="completionBanner.unlocked_achievements?.length" class="text-xs text-indigo-700 dark:text-indigo-300">
            Yangi yutuqlar: {{ completionBanner.unlocked_achievements.map(a => a.title).join(', ') }}
          </div>
        </div>

        <!-- Tugatish va navigatsiya tugmalari -->
        <div class="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
          <button
            :disabled="!lesson.prev_lesson_id"
            @click="router.push(`/lessons/${lesson.prev_lesson_id}`)"
            class="px-4 h-11 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-medium disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800 transition"
          >
            ← Oldingi dars
          </button>

          <button
            @click="handleComplete"
            :disabled="completing || (!lesson.is_completed && !canComplete())"
            class="px-6 h-11 rounded-xl font-semibold text-sm text-white transition"
            :class="lesson.is_completed
              ? 'bg-emerald-600 hover:bg-emerald-700'
              : canComplete()
                ? 'bg-brand hover:bg-brand-dark shadow-md shadow-indigo-500/20'
                : 'bg-slate-400 cursor-not-allowed'"
          >
            {{ completing ? 'Saqlanmoqda...' : lesson.is_completed ? '✓ Dars tugatilgan' : canComplete() ? 'Darsni tugatish (+XP)' : 'Shartlarni bajaring' }}
          </button>

          <button
            :disabled="!lesson.next_lesson_id"
            @click="router.push(`/lessons/${lesson.next_lesson_id}`)"
            class="px-4 h-11 rounded-xl border border-slate-200 dark:border-slate-700 text-sm font-medium disabled:opacity-40 hover:bg-slate-50 dark:hover:bg-slate-800 transition"
          >
            Keyingi dars →
          </button>
        </div>
      </div>
    </template>
  </div>
</template>
