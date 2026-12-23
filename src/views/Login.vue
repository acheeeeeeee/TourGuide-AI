<template>
  <div class="auth-page login-page">
    <div class="auth-card">
      <span class="auth-eyebrow">旅行账户</span>
      <h1 class="auth-title">欢迎回来</h1>
      <p class="auth-subtitle">
        登录后即可继续生成行程、整理手账，并把当前规划和你的账户关联起来。
      </p>

      <form class="auth-form" @submit.prevent="submit">
        <div class="form-field">
          <label class="form-label" for="login-name">用户名</label>
          <input
            id="login-name"
            v-model.trim="name"
            class="form-control"
            placeholder="请输入用户名"
            autocomplete="username"
          />
        </div>

        <div class="form-field">
          <label class="form-label" for="login-password">密码</label>
          <input
            id="login-password"
            v-model="password"
            type="password"
            class="form-control"
            placeholder="请输入密码"
            autocomplete="current-password"
          />
          <span class="form-hint">为了和后端校验保持一致，密码建议至少 6 位。</span>
        </div>

        <p v-if="error" class="inline-message error">{{ error }}</p>

        <div class="auth-footer">
          <button class="primary-button" type="submit" :disabled="loading">
            {{ loading ? '登录中...' : '登录并继续' }}
          </button>
          <router-link class="text-link" to="/register">没有账号？去注册</router-link>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login } from '../utils/api'
import { setUser } from '../utils/auth'

const router = useRouter()
const route = useRoute()
const name = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

const submit = async () => {
  error.value = ''
  if (!name.value || !password.value) {
    error.value = '用户名和密码不能为空'
    return
  }
  if (password.value.length < 6) {
    error.value = '密码至少需要 6 位'
    return
  }
  loading.value = true
  try {
    const res = await login(name.value, password.value)
    if (res && res.success) {
      setUser({ userId: res.userId, name: res.name || name.value })
      router.push(route.query.redirect || '/trip')
    } else {
      error.value = res && res.error ? res.error : (res && res.message) || '登录失败'
    }
  } catch (err) {
    error.value = err.message || '请求出错'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  background:
    radial-gradient(circle at top right, rgba(255, 220, 205, 0.72), transparent 32%),
    linear-gradient(180deg, rgba(252, 248, 244, 0.94) 0%, rgba(244, 239, 234, 0.98) 100%);
}
</style>
