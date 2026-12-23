<template>
  <aside class="sidebar">
    <div class="brand-block">
      <div class="logo">✈ 云途智旅</div>
      <p class="brand-copy">规划、记录和问答都放在同一个温暖面板里。</p>
    </div>

    <nav class="nav-list">
      <router-link to="/trip" class="nav-item" active-class="active-link">🗺 行程规划</router-link>
      <router-link to="/journal" class="nav-item" active-class="active-link">📝 旅行手账</router-link>
      <router-link to="/chat" class="nav-item" active-class="active-link">💬 智能问答</router-link>
      <router-link to="/history" class="nav-item" active-class="active-link">📂 历史记录</router-link>
    </nav>

    <div class="account-panel">
      <template v-if="loggedIn">
        <div class="user-card">
          <span class="user-label">当前登录</span>
          <strong class="user-name">{{ user.name || '旅行用户' }}</strong>
        </div>
        <button class="logout-btn" type="button" @click="handleLogout">退出</button>
      </template>
      <template v-else>
        <div class="guest-card">
          <span class="user-label">未登录</span>
          <p>登录后可保存行程，并在生成规划时自动附带 `user_id`。</p>
        </div>
        <div class="guest-actions">
          <router-link to="/login" class="account-link">登录</router-link>
          <router-link to="/register" class="account-link account-link-soft">注册</router-link>
        </div>
      </template>
    </div>
  </aside>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { AUTH_EVENT, getUser, logout } from '../utils/auth'

const route = useRoute()
const router = useRouter()
const user = ref(getUser())

const syncUser = () => {
  user.value = getUser()
}

const loggedIn = computed(() => user.value.userId !== null)

const handleLogout = () => {
  logout()
  router.push('/login')
}

watch(() => route.fullPath, syncUser)

onMounted(() => {
  window.addEventListener(AUTH_EVENT, syncUser)
  window.addEventListener('storage', syncUser)
})

onBeforeUnmount(() => {
  window.removeEventListener(AUTH_EVENT, syncUser)
  window.removeEventListener('storage', syncUser)
})
</script>

<style scoped>
.sidebar {
  width: 240px;
  min-height: 100vh;
  background: rgba(255, 255, 255, 0.88);
  border-right: 1px solid #eee0d6;
  padding: 28px 20px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 28px;
  backdrop-filter: blur(12px);
}
.logo {
  font-size: 20px;
  font-weight: 700;
  color: #352821;
}
.brand-copy {
  margin-top: 10px;
  color: #8d7f76;
  font-size: 13px;
  line-height: 1.6;
}
.nav-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
}
.nav-item {
  display: block;
  padding: 14px 16px;
  border-radius: 12px;
  color: #4a4a4a;
  text-decoration: none;
  font-size: 15px;
  position: relative;
  transition: background 0.2s ease, color 0.2s ease, transform 0.2s ease;
}
.nav-item:hover {
  background: #fff2ee;
  transform: translateX(2px);
}
.active-link {
  color: #bf4c32;
  font-weight: 700;
  background: #ffe8e1;
}
.active-link::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0;
  width: 3px;
  height: 100%;
  background: #ff7b64;
  border-top-left-radius: 12px;
  border-bottom-left-radius: 12px;
}
.account-panel {
  display: grid;
  gap: 12px;
}
.user-card,
.guest-card {
  padding: 16px;
  background: #fbf7f3;
  border: 1px solid #ebdfd5;
  border-radius: 18px;
  color: #6f6259;
}
.user-label {
  display: block;
  margin-bottom: 8px;
  font-size: 12px;
  color: #aa8e7f;
}
.user-name {
  display: block;
  color: #352821;
  font-size: 16px;
}
.guest-card p {
  margin: 0;
  line-height: 1.6;
  font-size: 13px;
}
.guest-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.account-link,
.logout-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 42px;
  border-radius: 14px;
  text-decoration: none;
  background: #e28668;
  color: #fff;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: transform 0.18s ease, opacity 0.18s ease;
}
.account-link-soft {
  background: #fff1ea;
  color: #c76445;
}
.account-link:hover,
.logout-btn:hover {
  transform: translateY(-1px);
}
</style>
