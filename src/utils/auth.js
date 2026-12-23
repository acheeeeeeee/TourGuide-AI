const USER_ID_KEY = 'userId'
const USER_NAME_KEY = 'userName'
const AUTH_EVENT = 'auth-changed'

const emitAuthChange = () => {
  window.dispatchEvent(new CustomEvent(AUTH_EVENT))
}

export function setUser({ userId, name }) {
  if (userId !== undefined && userId !== null) {
    localStorage.setItem(USER_ID_KEY, String(userId))
  }
  if (name !== undefined && name !== null) {
    localStorage.setItem(USER_NAME_KEY, String(name))
  }
  emitAuthChange()
}

export function getUserId() {
  const v = localStorage.getItem(USER_ID_KEY)
  if (!v) return null
  const n = Number(v)
  return Number.isNaN(n) ? null : n
}

export function getUserName() {
  return localStorage.getItem(USER_NAME_KEY) || ''
}

export function getUser() {
  return { userId: getUserId(), name: getUserName() }
}

export function isLoggedIn() {
  return getUserId() !== null
}

export function logout() {
  localStorage.removeItem(USER_ID_KEY)
  localStorage.removeItem(USER_NAME_KEY)
  emitAuthChange()
}

export default {
  setUser,
  getUserId,
  getUserName,
  getUser,
  isLoggedIn,
  logout,
}

export { AUTH_EVENT }
