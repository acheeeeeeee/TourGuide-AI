<template>
  <div class="page-shell">
    <div class="page-header">
      <h1>💬 智能旅行问答</h1>
    </div>

    <div class="chat-support">
      <div class="quick-chips">
        <button v-for="item in quickQuestions" :key="item" @click="sendQuick(item)">{{ item }}</button>
      </div>
      <div class="chat-panel">
        <div class="message-list">
          <div v-for="(message, index) in messages" :key="index" :class="['message', message.role]">
            <div class="message-content">{{ message.text }}</div>
            <button
              v-if="message.role === 'ai'"
              class="apply-btn"
              @click="applyToTrip(message.text)">
              📌 应用到行程
            </button>
          </div>
        </div>
        <div class="chat-input-row">
          <input v-model="chatText" placeholder="输入你的旅行问题..." @keyup.enter="sendMessage" />
          <button @click="sendMessage">发送</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { sendChat } from '../utils/api'
import { saveChatMessages, loadChatMessages } from '../utils/appStore'

const chatText = ref('')
// ★ 从 localStorage 恢复聊天记录
const messages = ref(loadChatMessages())
const quickQuestions = [
  '推荐一个 3 天城市行程',
  '适合家庭出游的目的地有哪些？',
  '行李清单应该准备什么？',
]

// ★ 自动持久化聊天记录
watch(messages, (val) => { saveChatMessages(val) }, { deep: true })

const sendMessage = async () => {
  if (!chatText.value.trim()) return
  messages.value.push({ role: 'user', text: chatText.value })
  const question = chatText.value
  chatText.value = ''

  try {
    const response = await sendChat(question, '')  // 第二个参数改空字符串
    const reply = response?.reply || response?.error || 'AI 未返回内容，请重试。'
    messages.value.push({ role: 'ai', text: reply })
  } catch (error) {
    messages.value.push({ role: 'ai', text: '请求失败，请检查网络。' })
  }
}

const sendQuick = (question) => {
  chatText.value = question
  sendMessage()
}

const applyToTrip = (text) => {
  messages.value.push({ role: 'system', text: `已将问答内容应用到行程：${text}` })
}
</script>

<style scoped>
.page-shell {
  padding: 28px;
}
.page-header h1 {
  margin: 0 0 20px;
  font-size: 28px;
}
.chat-support {
  display: grid;
  gap: 20px;
}
.quick-chips {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.quick-chips button {
  border: 1px solid #dfe1e6;
  background: #fff;
  border-radius: 999px;
  padding: 10px 14px;
  cursor: pointer;
}
.chat-panel {
  background: #ffffff;
  border-radius: 24px;
  padding: 24px;
  box-shadow: 0 12px 32px rgba(82, 92, 122, 0.08);
  display: flex;
  flex-direction: column;
  min-height: 520px;
}
.message-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.message {
  max-width: 78%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.message.user {
  align-self: flex-end;
}
.message.ai {
  align-self: flex-start;
}
.message.system {
  align-self: center;
  opacity: 0.75;
}
.message-content {
  padding: 14px 18px;
  border-radius: 22px;
  line-height: 1.6;
}
.message.user .message-content {
  background: #c7e8ff;
  color: #11456f;
}
.message.ai .message-content {
  background: #ddf7d6;
  color: #2f5f32;
}
.apply-btn {
  border: none;
  background: transparent;
  color: #5d7f95;
  cursor: pointer;
  align-self: flex-start;
}
.chat-input-row {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}
.chat-input-row input {
  flex: 1;
  border: 1px solid #d7d7dc;
  border-radius: 18px;
  padding: 14px 16px;
}
.chat-input-row button {
  border: none;
  background: #ff9277;
  color: #fff;
  border-radius: 18px;
  padding: 14px 20px;
  cursor: pointer;
}
</style>