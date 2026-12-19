import { reactive } from 'vue'
import {
  clearTokens,
  getMe,
  getNotifications,
  getRefreshToken,
  getToken,
  logoutApi,
  markAllNotificationsRead,
  markNotificationRead,
  saveTokens,
  updateMe,
} from './api'

function loadCachedUser() {
  try {
    return JSON.parse(localStorage.getItem('yonalishuz_user'))
  } catch {
    return null
  }
}

function applyDarkClass(enabled) {
  document.documentElement.classList.toggle('dark', Boolean(enabled))
  localStorage.setItem('yonalishuz_dark', enabled ? '1' : '0')
}

const initialDark = localStorage.getItem('yonalishuz_dark') === '1'
applyDarkClass(initialDark)

export const store = reactive({
  user: loadCachedUser(),
  darkMode: initialDark,
  notifications: [],
  unreadCount: 0,
  toast: null,
  authChecked: false,
})

let toastTimer = null

export function showToast(message, type = 'success') {
  store.toast = { message, type }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    store.toast = null
  }, 3800)
}

export function setUser(userObj) {
  store.user = userObj
  if (userObj) {
    localStorage.setItem('yonalishuz_user', JSON.stringify(userObj))
    if (typeof userObj.dark_mode === 'boolean') {
      store.darkMode = userObj.dark_mode
      applyDarkClass(userObj.dark_mode)
    }
  } else {
    localStorage.removeItem('yonalishuz_user')
  }
}

export function setSession(data) {
  saveTokens(data)
  if (data?.user) {
    setUser(data.user)
  }
}

export async function refreshUser() {
  if (!getToken()) return null
  const me = await getMe()
  setUser(me)
  return me
}

export async function refreshNotifications() {
  if (!getToken()) return
  try {
    const data = await getNotifications()
    store.notifications = data.items || []
    store.unreadCount = data.unread_count || 0
  } catch {
    // Silent failure if network hiccups
  }
}

export async function readNotification(id) {
  await markNotificationRead(id)
  const target = store.notifications.find(n => n.id === id)
  if (target && !target.is_read) {
    target.is_read = true
    store.unreadCount = Math.max(0, store.unreadCount - 1)
  }
}

export async function readAllNotifications() {
  await markAllNotificationsRead()
  store.notifications.forEach(n => {
    n.is_read = true
  })
  store.unreadCount = 0
}

export async function initAuth() {
  if (getToken()) {
    try {
      await refreshUser()
      await refreshNotifications()
    } catch (err) {
      if (err.status === 401) {
        clearSession()
      }
    }
  } else {
    store.user = null
  }
  store.authChecked = true
}

export function clearSession() {
  clearTokens()
  setUser(null)
  store.notifications = []
  store.unreadCount = 0
}

export async function logout() {
  const refresh = getRefreshToken()
  if (refresh && getToken()) {
    try {
      await logoutApi(refresh)
    } catch {
      // ignore network error on logout
    }
  }
  clearSession()
}

export async function toggleDarkMode() {
  const next = !store.darkMode
  store.darkMode = next
  applyDarkClass(next)
  if (getToken() && store.user) {
    try {
      const updated = await updateMe({ dark_mode: next })
      setUser(updated)
    } catch {
      // keep local dark mode
    }
  }
}
