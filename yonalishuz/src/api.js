const configuredServer = import.meta.env.VITE_API_SERVER?.trim()
const isLocalFrontend = ['localhost', '127.0.0.1'].includes(window.location.hostname)
const defaultServer = isLocalFrontend ? 'http://127.0.0.1:8000' : window.location.origin
export const SERVER = (configuredServer || defaultServer).replace(/\/+$/, '')
const BASE = SERVER + '/api'

export const getToken = () => localStorage.getItem('yonalishuz_access')
export const getRefreshToken = () => localStorage.getItem('yonalishuz_refresh')

export function saveTokens({ access, refresh } = {}) {
  if (access) localStorage.setItem('yonalishuz_access', access)
  if (refresh) localStorage.setItem('yonalishuz_refresh', refresh)
}

export function clearTokens() {
  localStorage.removeItem('yonalishuz_access')
  localStorage.removeItem('yonalishuz_refresh')
}

export function mediaUrl(path) {
  if (!path) return ''
  return /^https?:\/\//.test(path) ? path : SERVER + (path.startsWith('/') ? '' : '/') + path
}

function errorText(data) {
  if (!data) return ''
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.map(errorText).join('\n')
  if (typeof data === 'object') return Object.values(data).map(errorText).filter(Boolean).join('\n')
  return String(data)
}

let refreshPromise = null

async function refreshAccess() {
  if (refreshPromise) return refreshPromise
  const refresh = getRefreshToken()
  if (!refresh) return false

  refreshPromise = (async () => {
    try {
      const res = await fetch(BASE + '/token/refresh/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
      })
      if (!res.ok) return false
      saveTokens(await res.json())
      return true
    } catch {
      return false
    } finally {
      refreshPromise = null
    }
  })()

  return refreshPromise
}

export async function api(path, { method = 'GET', body, isFormData = false } = {}, retry = true) {
  const headers = {}
  if (!isFormData) {
    headers['Content-Type'] = 'application/json'
  }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let res
  try {
    res = await fetch(BASE + path, {
      method,
      headers,
      body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
    })
  } catch {
    throw new Error('Serverga ulanib boʻlmadi. Internet aloqasi yoki backend ishlayotganini tekshiring.')
  }

  if (res.status === 401 && token && retry && (await refreshAccess())) {
    return api(path, { method, body, isFormData }, false)
  }
  if (res.status === 204) return null

  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const err = new Error(errorText(data) || `Server soʻrovi xatoligi (${res.status})`)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

const list = async path => {
  const data = await api(path)
  return Array.isArray(data) ? data : (data?.results ?? [])
}

export const sohaId = kurs => kurs?.soha?.id ?? kurs?.soha

// Auth & Profile
export const loginApi = payload => api('/login/', { method: 'POST', body: payload })
export const registerApi = payload => api('/register/', { method: 'POST', body: payload })
export const logoutApi = refresh => api('/logout/', { method: 'POST', body: { refresh } })
export const getMe = () => api('/me/')
export const updateMe = (body, isFormData = false) => api('/me/', { method: 'PATCH', body, isFormData })
export const changePasswordApi = payload => api('/change-password/', { method: 'POST', body: payload })
export const requestPasswordResetApi = payload => api('/password-reset/request/', { method: 'POST', body: typeof payload === 'string' ? { phone: payload } : payload })
export const confirmPasswordResetApi = payload => api('/password-reset/confirm/', { method: 'POST', body: payload })

// Fields, Courses, Lessons
export const getSohalar = () => list('/fields/')
export const getKurslar = (params = {}) => {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') sp.set(k, v)
  })
  const q = sp.toString()
  return list('/courses/' + (q ? `?${q}` : ''))
}
export const getCourseDetail = id => api(`/courses/${id}/`)
export const enrollCourse = id => api(`/courses/${id}/enroll/`, { method: 'POST' })
export const toggleFavoriteCourse = id => api(`/courses/${id}/favorite/`, { method: 'POST' })
export const getCourseLessons = courseId => list(`/lessons/?kurs=${encodeURIComponent(courseId)}`)
export const getLessonDetail = id => api(`/lessons/${id}/`)
export const completeLesson = id => api(`/lessons/${id}/complete/`, { method: 'POST' })
export const markLessonVideoWatched = id => api(`/lessons/${id}/video-watched/`, { method: 'POST' })
export const logLessonStudyTime = (id, minutes = 1) => api(`/lessons/${id}/study-time/`, { method: 'POST', body: { minutes } })

// Exercises & Tests
export const getExercises = (params = {}) => {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') sp.set(k, v)
  })
  const q = sp.toString()
  return list('/exercises/' + (q ? `?${q}` : ''))
}
export const getExerciseDetail = id => api(`/exercises/${id}/`)
export const submitExercise = (id, payload) => api(`/exercises/${id}/submit/`, { method: 'POST', body: payload })
export const getExerciseHistory = () => list('/exercises/history/')
export const getExerciseMistakes = () => list('/exercises/mistakes/')
export const getLessonNote = id => api(`/lessons/${id}/notes/`)
export const saveLessonNote = (id, body) => api(`/lessons/${id}/notes/`, { method: 'PUT', body })
export const getLessonDiscussion = id => list(`/lessons/${id}/discussion/`)
export const postLessonDiscussion = (id, body) => api(`/lessons/${id}/discussion/`, { method: 'POST', body })
export const getCourseReviews = id => api(`/courses/${id}/reviews/`)
export const saveCourseReview = (id, body) => api(`/courses/${id}/reviews/`, { method: 'POST', body })

// Activity, Achievements, Leaderboard
export const getActivity = () => api('/activity/')
export const logStudyTime = minutes => api('/activity/log/', { method: 'POST', body: { minutes } })
export const getAchievements = () => api('/achievements/')
export const getLeaderboard = (period = 'all') => api(`/leaderboard/?period=${encodeURIComponent(period)}`)

// Notifications, Schedule, Certificates
export const getNotifications = () => api('/notifications/')
export const markNotificationRead = id => api(`/notifications/${id}/read/`, { method: 'POST' })
export const markAllNotificationsRead = () => api('/notifications/read-all/', { method: 'POST' })
export const getPushConfig = () => api('/notifications/push/config/')
export const savePushSubscription = subscription => api('/notifications/push/subscriptions/', { method: 'POST', body: { subscription } })
export const removePushSubscription = endpoint => api('/notifications/push/subscriptions/', { method: 'DELETE', body: { endpoint } })
export const getTelegramStatus = () => api('/telegram/link/')
export const createTelegramLink = () => api('/telegram/link/', { method: 'POST' })
export const disconnectTelegram = () => api('/telegram/link/', { method: 'DELETE' })
export const getTelegramBotInfo = (start = '') => api(`/telegram/bot/${start ? `?start=${encodeURIComponent(start)}` : ''}`)
export const requestTelegramLoginCode = body => api('/telegram/login/code/request/', { method: 'POST', body })
export const confirmTelegramLoginCode = body => api('/telegram/login/code/confirm/', { method: 'POST', body })
export const getSchedule = () => list('/schedule/')
export const createScheduleItem = body => api('/schedule/', { method: 'POST', body })
export const updateScheduleItem = (id, body) => api(`/schedule/${id}/`, { method: 'PATCH', body })
export const deleteScheduleItem = id => api(`/schedule/${id}/`, { method: 'DELETE' })
export const getCertificates = () => list('/certificates/')
export const getCertificateDetail = code => api(`/certificates/${encodeURIComponent(code)}/`)

// Admin Panel
export const getAdminStats = () => api('/admin/stats/')
export const adminGetFields = () => list('/admin/fields/')
export const adminCreateField = (body, isFormData = false) => api('/admin/fields/', { method: 'POST', body, isFormData })
export const adminUpdateField = (id, body, isFormData = false) => api(`/admin/fields/${id}/`, { method: 'PATCH', body, isFormData })
export const adminDeleteField = id => api(`/admin/fields/${id}/`, { method: 'DELETE' })

export const adminGetCourses = () => list('/admin/courses/')
export const adminCreateCourse = (body, isFormData = false) => api('/admin/courses/', { method: 'POST', body, isFormData })
export const adminUpdateCourse = (id, body, isFormData = false) => api(`/admin/courses/${id}/`, { method: 'PATCH', body, isFormData })
export const adminDeleteCourse = id => api(`/admin/courses/${id}/`, { method: 'DELETE' })

export const adminGetLessons = (kursId = '') => list('/admin/lessons/' + (kursId ? `?kurs=${kursId}` : ''))
export const adminCreateLesson = (body, isFormData = false) => api('/admin/lessons/', { method: 'POST', body, isFormData })
export const adminUpdateLesson = (id, body, isFormData = false) => api(`/admin/lessons/${id}/`, { method: 'PATCH', body, isFormData })
export const adminDeleteLesson = id => api(`/admin/lessons/${id}/`, { method: 'DELETE' })

export const adminGetExercises = () => list('/admin/exercises/')
export const adminCreateExercise = body => api('/admin/exercises/', { method: 'POST', body })
export const adminUpdateExercise = (id, body) => api(`/admin/exercises/${id}/`, { method: 'PATCH', body })
export const adminDeleteExercise = id => api(`/admin/exercises/${id}/`, { method: 'DELETE' })

export const adminGetQuestions = setId => list(`/admin/questions/${setId ? `?exercise_set=${setId}` : ''}`)
export const adminCreateQuestion = body => api('/admin/questions/', { method: 'POST', body })
export const adminUpdateQuestion = (id, body) => api(`/admin/questions/${id}/`, { method: 'PATCH', body })
export const adminDeleteQuestion = id => api(`/admin/questions/${id}/`, { method: 'DELETE' })

export const adminGetAchievements = () => list('/admin/achievements/')
export const adminCreateAchievement = body => api('/admin/achievements/', { method: 'POST', body })
export const adminUpdateAchievement = (id, body) => api(`/admin/achievements/${id}/`, { method: 'PATCH', body })
export const adminDeleteAchievement = id => api(`/admin/achievements/${id}/`, { method: 'DELETE' })

export const adminGetUsers = () => list('/admin/users/')
export const adminCreateUser = body => api('/admin/users/', { method: 'POST', body })
export const adminUpdateUser = (id, body) => api(`/admin/users/${id}/`, { method: 'PATCH', body })

export const adminGetSections = (kursId = '') => list('/admin/sections/' + (kursId ? `?kurs=${kursId}` : ''))
export const adminCreateSection = body => api('/admin/sections/', { method: 'POST', body })
export const adminUpdateSection = (id, body) => api(`/admin/sections/${id}/`, { method: 'PATCH', body })
export const adminDeleteSection = id => api(`/admin/sections/${id}/`, { method: 'DELETE' })

export const adminGetContacts = (holat = '') => list('/admin/contacts/' + (holat ? `?holat=${holat}` : ''))
export const adminUpdateContact = (id, body) => api(`/admin/contacts/${id}/`, { method: 'PATCH', body })
export const adminDeleteContact = id => api(`/admin/contacts/${id}/`, { method: 'DELETE' })

export const adminGetNotifications = () => list('/admin/notifications/')
export const adminSendNotification = body => api('/admin/notifications/', { method: 'POST', body })

export const adminGetCertificates = () => list('/admin/certificates/')
export const adminDeleteCertificate = id => api(`/admin/certificates/${id}/`, { method: 'DELETE' })

// Oʻquvchi murojaati
export const getMyContacts = () => list('/contact/')
export const sendContact = body => api('/contact/', { method: 'POST', body })

// Kasb tanlash testi
export const getCareerQuestions = () => api('/career/questions/')
export const saveCareerResult = answers => api('/career/save-result/', { method: 'POST', body: { answers } })
