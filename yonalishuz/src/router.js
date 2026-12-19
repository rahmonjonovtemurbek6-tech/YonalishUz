import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from './api'
import { initAuth, store } from './store'

import OnboardingScreen from './components/OnboardingScreen.vue'
import LoginScreen from './components/LoginScreen.vue'
import RegisterScreen from './components/RegisterScreen.vue'
import HomeScreen from './components/HomeScreen.vue'
import SohalarScreen from './components/SohalarScreen.vue'
import CoursesScreen from './components/CoursesScreen.vue'
import CourseDetailScreen from './components/CourseDetailScreen.vue'
import LessonScreen from './components/LessonScreen.vue'
import MashqlarScreen from './components/MashqlarScreen.vue'
import QuizScreen from './components/QuizScreen.vue'
import ActivityScreen from './components/ActivityScreen.vue'
import AchievementsScreen from './components/AchievementsScreen.vue'
import RatingScreen from './components/RatingScreen.vue'
import ProfileScreen from './components/ProfileScreen.vue'
import AdminScreen from './components/AdminScreen.vue'
import CareerPathScreen from './components/CareerPathScreen.vue'
import MistakesScreen from './components/MistakesScreen.vue'

const routes = [
  { path: '/onboarding', name: 'onboarding', component: OnboardingScreen, meta: { guestOnly: true } },
  { path: '/login', name: 'login', component: LoginScreen, meta: { guestOnly: true } },
  { path: '/register', name: 'register', component: RegisterScreen, meta: { guestOnly: true } },
  { path: '/', name: 'home', component: HomeScreen, meta: { requiresAuth: true } },
  { path: '/fields', name: 'fields', component: SohalarScreen, meta: { requiresAuth: true } },
  { path: '/courses', name: 'courses', component: CoursesScreen, meta: { requiresAuth: true } },
  { path: '/courses/:id', name: 'course-detail', component: CourseDetailScreen, meta: { requiresAuth: true } },
  { path: '/lessons/:id', name: 'lesson', component: LessonScreen, meta: { requiresAuth: true } },
  { path: '/exercises', name: 'exercises', component: MashqlarScreen, meta: { requiresAuth: true } },
  { path: '/exercises/mistakes', name: 'mistakes', component: MistakesScreen, meta: { requiresAuth: true } },
  { path: '/exercises/:id', name: 'exercise-play', component: QuizScreen, meta: { requiresAuth: true } },
  { path: '/career-path', name: 'career-path', component: CareerPathScreen, meta: { requiresAuth: true } },
  { path: '/activity', name: 'activity', component: ActivityScreen, meta: { requiresAuth: true } },
  { path: '/achievements', name: 'achievements', component: AchievementsScreen, meta: { requiresAuth: true } },
  { path: '/rating', name: 'rating', component: RatingScreen, meta: { requiresAuth: true } },
  { path: '/profile', name: 'profile', component: ProfileScreen, meta: { requiresAuth: true } },
  { path: '/admin', name: 'admin', component: AdminScreen, meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async to => {
  if (!store.authChecked) {
    await initAuth()
  }

  const isLoggedIn = Boolean(getToken() && store.user)

  if (to.meta.requiresAuth && !isLoggedIn) {
    const seenOnboarding = localStorage.getItem('yonalishuz_onboarded') === '1'
    return { name: seenOnboarding ? 'login' : 'onboarding' }
  }

  if (to.meta.guestOnly && isLoggedIn) {
    return { name: 'home' }
  }

  if (to.meta.requiresAdmin && !store.user?.is_staff && !store.user?.is_superuser) {
    return { name: 'home' }
  }

  return true
})

export default router
