<template>
  <div class="auth-page register-page">
    <div class="auth-card">
      <span class="auth-eyebrow">创建账户</span>
      <h1 class="auth-title">开始你的旅行记录</h1>
      <p class="auth-subtitle">
        注册成功后会自动登录并跳转到行程规划页，整个体验会更顺一点。
      </p>

      <form class="auth-form" @submit.prevent="submit">
        <div class="form-field">
          <label class="form-label" for="register-name">用户名</label>
          <input
            id="register-name"
            v-model.trim="name"
            class="form-control"
            placeholder="请输入用户名"
            autocomplete="username"
          />
        </div>

        <div class="form-field">
          <label class="form-label" for="register-password">密码</label>
          <input
            id="register-password"
            v-model="password"
            type="password"
            class="form-control"
            placeholder="请输入密码（至少 6 位）"
            autocomplete="new-password"
          />
        </div>

        <div class="form-field">
          <label class="form-label" for="register-confirm">确认密码</label>
          <input
            id="register-confirm"
            v-model="confirmPassword"
            type="password"
            class="form-control"
            placeholder="请再次输入密码"
            autocomplete="new-password"
          />
          <span class="form-hint">注册后前端只保存 `userId` 和用户名，不会保存密码。</span>
        </div>

        <p v-if="error" class="inline-message error">{{ error }}</p>
        <p v-if="successMessage" class="inline-message success">{{ successMessage }}</p>

        <div class="auth-footer">
          <button class="primary-button" type="submit" :disabled="loading">
            {{ loading ? '注册中...' : '注册并自动登录' }}
          </button>
          <router-link class="text-link" to="/login">已有账号？去登录</router-link>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { register, login } from '../utils/api'
import { setUser } from '../utils/auth'

const router = useRouter()
const name = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const error = ref('')
const successMessage = ref('')

const submit = async () => {
  error.value = ''
  successMessage.value = ''
  if (!name.value || !password.value) { error.value = '用户名和密码不能为空'; return }
  if (password.value.length < 6) { error.value = '密码至少 6 位'; return }
  if (password.value !== confirmPassword.value) { error.value = '两次密码不一致'; return }
  loading.value = true
  try {
    const res = await register(name.value, password.value)
    if (res && res.success) {
      successMessage.value = res.message || '注册成功，正在为你自动登录...'
      // 注册成功后尝试自动登录
      try {
        const loginRes = await login(name.value, password.value)
        if (loginRes && loginRes.success) {
          setUser({ userId: loginRes.userId, name: loginRes.name || name.value })
          router.push('/trip')
          return
        }
      } catch (e) {
        // ignore
      }
      successMessage.value = '注册成功，请重新登录'
      router.push('/login')
    } else {
      error.value = res && res.error ? res.error : (res && res.message) || '注册失败'
    }
  } catch (err) {
    error.value = err.message || '请求出错'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  background:
    radial-gradient(circle at top left, rgba(255, 226, 213, 0.76), transparent 34%),
    linear-gradient(180deg, rgba(252, 248, 244, 0.96) 0%, rgba(244, 239, 234, 1) 100%);
}
</style>
