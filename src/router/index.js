import { createRouter, createWebHistory } from 'vue-router'
import TripPlan from '../views/TripPlan.vue'
import Journal from '../views/Journal.vue'
import Chat from '../views/Chat.vue'
import History from '../views/History.vue'
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import { isLoggedIn } from '../utils/auth'

const routes = [
  { path: '/', redirect: '/trip' },
  { path: '/trip', component: TripPlan, meta: { requiresAuth: true } },
  { path: '/login', component: Login, meta: { guestOnly: true } },
  { path: '/register', component: Register, meta: { guestOnly: true } },
  { path: '/journal', component: Journal, meta: { requiresAuth: true } },
  { path: '/chat', component: Chat, meta: { requiresAuth: true } },
  { path: '/history', component: History, meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth && !isLoggedIn()) {
    return next({
      path: '/login',
      query: {
        redirect: to.fullPath,
      },
    })
  }

  if (to.meta.guestOnly && isLoggedIn()) {
    return next('/trip')
  }

  next()
})

export default router
