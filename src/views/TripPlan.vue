<template>
  <div class="page-shell">
    <div class="page-header">
      <h1>🗺 智能行程规划</h1>
    </div>

    <div class="page-content">
      <div class="planner-card">
        <div class="form-grid">
          <label>
            目的地
            <input v-model="form.dest" placeholder="输入目的地" />
          </label>
          <label>
            天数
            <select v-model.number="form.days">
              <option v-for="n in maxTripDays" :key="n" :value="n">{{ n }} 天</option>
            </select>
          </label>
          <label class="full-width">
            偏好
            <div class="tag-select">
              <button
                v-for="option in preferenceOptions"
                :key="option"
                type="button"
                :class="{'tag-active': form.preferences.includes(option)}"
                @click="togglePreference(option)">
                {{ option }}
              </button>
            </div>
          </label>
          <label>
            预算
            <input type="number" v-model.number="form.budget" min="0" placeholder="例如 3000" />
          </label>
          <label>
            出行月份
            <select v-model.number="form.month">
              <option disabled value="">请选择月份</option>
              <option v-for="month in monthOptions" :key="month.value" :value="month.value">{{ month.label }}</option>
            </select>
          </label>
          <label>
            同行人
            <select v-model="form.companion">
              <option disabled value="">请选择同行人</option>
              <option v-for="person in travelerOptions" :key="person" :value="person">{{ person }}</option>
            </select>
          </label>
          <label class="full-width">
            备注
            <textarea v-model="form.notes" rows="3" placeholder="写一些特别要求或备注"></textarea>
          </label>
        </div>

        <div class="action-row">
                    <button @click="generatePlan">✨ 生成行程</button>
          <button @click="savePlan">💾 保存</button>
          <button @click="gotoJournal">📝 去手账 →</button>
        </div>
        <div v-if="requestMessage" class="request-message">{{ requestMessage }}</div>
      </div>

      <div class="result-card">
        <div class="result-section">
          <h2>行程结果</h2>
          <div v-if="dayCards.length" class="day-carousel">
            <div class="carousel-nav">
              <button class="nav-btn" :disabled="currentDayIndex === 0" @click="prevDay">←</button>
              <span class="carousel-index">{{ currentDayIndex + 1 }} / {{ dayCards.length }}</span>
              <button class="nav-btn" :disabled="currentDayIndex >= dayCards.length - 1" @click="nextDay">→</button>
            </div>
            <div class="card-stack">
              <div
                v-for="(card, index) in dayCards"
                :key="card.title"
                class="stack-card"
                :class="getCardStackClass(index)"
              >
                <button v-if="index === currentDayIndex" class="flip-btn" @click="toggleFlip(index)">
                  {{ flippedIndex === index ? '收起' : '翻转' }}
                </button>
                <div class="stack-card-inner" :class="{ flipped: flippedIndex === index }">
                  <div class="card-face card-front">
                    <h3>{{ card.title }}</h3>
                    <div v-for="(line, lineIndex) in card.content" :key="lineIndex" class="day-line">
                      {{ line }}
                    </div>
                  </div>
                                    <div class="card-face card-back">
                                    <h3>{{ card.title }}</h3>
                                    <p class="back-label">💡 旅行小贴士</p>
                                    <div class="tips-list">
                                      <div v-for="(tip, tipIndex) in card.tips" :key="tipIndex" class="tip-item">
                                        <span class="tip-bullet">✦</span>
                                        <span class="tip-text">{{ tip }}</span>
                                      </div>
                                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="dot-row">
              <span
                v-for="(item, index) in dayCards"
                :key="index"
                class="dot"
                :class="{ active: index === currentDayIndex }"
              ></span>
            </div>
          </div>
          <div v-else class="empty-state">生成后结果会显示在这里。</div>
        </div>
                <div class="history-section">
          <h2>提示</h2>
          <p class="history-hint">点击「💾 保存」将行程保存到历史记录，可在侧边栏「📂 历史记录」中查看。</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { generateTrip, saveTripToHistory } from '../utils/api'
import { getUserId, logout } from '../utils/auth'
import {
  saveTripForm,
  loadTripForm,
  saveTripResult,
  loadTripResult,
  saveTripCardIndex,
  loadTripCardIndex,
  clearDependentData,
} from '../utils/appStore'

const router = useRouter()

// ★ 预置通用旅行贴士（当 API 未返回时随机使用）
const FALLBACK_TIPS = [
  '出行前查看天气预报，备好雨具和防晒用品',
  '随身携带保温杯，景区热水通常免费提供',
  '穿舒适的运动鞋，一天走一两万步很正常',
  '提前下载离线地图，部分景区信号较差',
  '备些现金零钱，有些小店只收现金',
  '热门景点建议早上开门就冲，避开人流高峰',
  '品尝当地美食前先问清价格，避免"天价"账单',
  '随身带个充电宝，导航拍照很费电',
]

/** 从预置贴士中随机抽取指定条数 */
function getRandomFallbackTips(count = 2) {
  const shuffled = [...FALLBACK_TIPS].sort(() => Math.random() - 0.5)
  return shuffled.slice(0, Math.min(count, FALLBACK_TIPS.length))
}

// ★ 从 localStorage 恢复表单数据
const form = reactive(loadTripForm())

const maxTripDays = 10
const preferenceOptions = ['自然风光', '美食推荐', '文化体验', '轻松休闲', '探险玩法']
const monthOptions = Array.from({ length: 12 }, (_, index) => ({
  label: `${index + 1}月`,
  value: index + 1,
}))
const travelerOptions = ['情侣', '父母','带娃', '朋友', '独自']

// ★ 从 localStorage 恢复结果数据
const planResult = ref(loadTripResult())
const dailyTips = ref([])  // ★ 存储每日贴士
const currentDayIndex = ref(loadTripCardIndex())
const flippedIndex = ref(-1)
const requestMessage = ref('')

// ★ 自动持久化：表单变化时保存
watch(
  () => ({ ...form }),
  () => { saveTripForm({ ...form }) },
  { deep: true }
)

// ★ 自动持久化：行程结果变化时保存
watch(planResult, (val) => { saveTripResult(val) })

// ★ 自动持久化：卡片索引变化时保存
watch(currentDayIndex, (val) => { saveTripCardIndex(val) })

// ★ 组件挂载时，兼容旧的 localStorage 键（currentTrip/currentDest/currentDays）
onMounted(() => {
  const oldTrip = localStorage.getItem('currentTrip')
  if (!planResult.value && oldTrip) {
    planResult.value = oldTrip
    saveTripResult(oldTrip)
  }
})

const getDayHeading = (line) => {
  const patterns = [
    { regex: /^Day\s*(\d+)\s*[:：]/i, title: (n) => `Day ${n}` },
    { regex: /^Day(\d+)\s*[:：]/i, title: (n) => `Day ${n}` },
    { regex: /^第\s*(\d+)\s*天\s*[:：]?/i, title: (n) => `Day ${n}` },
  ]

  for (const pattern of patterns) {
    const match = line.match(pattern.regex)
    if (match) {
      return { title: pattern.title(match[1]), number: match[1] }
    }
  }

  return null
}

const dayCards = computed(() => {
  const rawText = planResult.value || ''
  if (!rawText.trim()) {
    return []
  }

  const lines = rawText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)

  if (!lines.length) {
    return []
  }

  const cards = []
  let current = null
  let dayNumber = 0

  lines.forEach((line) => {
    const heading = getDayHeading(line)
    if (heading) {
      if (current && current.content.length) {
        cards.push(current)
      }
      dayNumber += 1
      const headingText = line.replace(/^Day\s*\d+\s*[:：]/i, '').replace(/^Day\d+\s*[:：]/i, '').replace(/^第\s*\d+\s*天\s*[:：]?/i, '').trim()
      current = {
        title: heading.title,
        content: headingText ? [headingText] : [],
        dayIndex: dayNumber - 1, // ★ 记录该天在 dailyTips 中的索引
      }
      return
    }

    if (!current) {
      current = { title: '行程总览', content: [], dayIndex: 0 }
    }

    if (line) {
      current.content.push(line)
    }
  })

  if (current && current.content.length) {
    cards.push(current)
  }

  if (!cards.length) {
    return [{ title: '行程总览', content: [rawText], dayIndex: 0 }]
  }

    // ★ 将 dailyTips 关联到每张卡片上，为空时用随机通用贴士
  return cards.map((card) => ({
    ...card,
    tips: (dailyTips.value[card.dayIndex] && dailyTips.value[card.dayIndex].length)
      ? dailyTips.value[card.dayIndex]
      : getRandomFallbackTips(2),
  }))
})

const getCardStackClass = (index) => {
  const diff = index - currentDayIndex.value
  if (diff === 0) return 'active'
  if (diff === -1 || diff === 1) return diff < 0 ? 'behind-left' : 'behind-right'
  return 'far'
}

const toggleFlip = (index) => {
  flippedIndex.value = flippedIndex.value === index ? -1 : index
}

const prevDay = () => {
  if (currentDayIndex.value > 0) {
    currentDayIndex.value -= 1
    flippedIndex.value = -1
  }
}

const nextDay = () => {
  if (currentDayIndex.value < dayCards.value.length - 1) {
    currentDayIndex.value += 1
    flippedIndex.value = -1
  }
}

const togglePreference = (option) => {
  const index = form.preferences.indexOf(option)
  if (index >= 0) {
    form.preferences.splice(index, 1)
  } else {
    form.preferences.push(option)
  }
}

const generatePlan = async () => {
  requestMessage.value = ''
  const userId = getUserId()
  if (!userId) {
    requestMessage.value = '请先登录后再生成行程。'
    router.push({ path: '/login', query: { redirect: '/trip' } })
    return
  }

  planResult.value = '正在生成行程，请稍候...'
  try {
    const safeDays = Math.min(Math.max(Number(form.days) || 1, 1), maxTripDays)
    if (form.days !== safeDays) {
      form.days = safeDays
    }
    const payload = {
      ...form,
      days: safeDays,
      tags: form.preferences,
      user_id: userId,
    }
        const response = await generateTrip(payload)
        planResult.value = response?.trip || response?.tripText || response?.error || '生成失败'
    // ★ 保存每日贴士
    if (response?.dailyTips && Array.isArray(response.dailyTips)) {
      dailyTips.value = response.dailyTips
    } else {
      dailyTips.value = []
    }
    currentDayIndex.value = 0
    if (response?.trip || response?.tripText) {
      // 保留旧键用于兼容 Journal/Chat 读取
      localStorage.setItem('currentTrip', response.trip || response.tripText)
      localStorage.setItem('currentDest', form.dest)
      localStorage.setItem('currentDays', String(form.days))

      // ★ 用户重新生成行程 → 清除手账和聊天数据（初始输入已改变）
      clearDependentData()
    }
  } catch (error) {
    if (error?.status === 401) {
      requestMessage.value = error.message || '登录状态已失效，请重新登录。'
      planResult.value = '登录状态已失效，正在返回登录页...'
      logout()
      router.push({ path: '/login', query: { redirect: '/trip' } })
      return
    }

    requestMessage.value = error?.message || '请求出错，请检查网络。'
    planResult.value = requestMessage.value
  }
}

const savePlan = async () => {
  if (!form.dest) {
    requestMessage.value = '请先输入目的地'
    return
  }
  if (!planResult.value || planResult.value === '生成后结果会显示在这里。') {
    requestMessage.value = '请先生成行程再保存'
    return
  }
  const userId = getUserId()
  if (!userId) {
    requestMessage.value = '请先登录'
    router.push({ path: '/login', query: { redirect: '/trip' } })
    return
  }

  requestMessage.value = '正在保存...'
  try {
    const response = await saveTripToHistory({
      user_id: userId,
      dest: form.dest,
      days: form.days,
      budget: form.budget,
      month: form.month,
      companion: form.companion,
      preferences: form.preferences,
      notes: form.notes,
      rawPlan: planResult.value,
    })
    if (response?.success) {
      requestMessage.value = '✅ 行程已保存到历史记录！'
    } else {
      requestMessage.value = response?.error || '保存失败'
    }
  } catch (err) {
    requestMessage.value = err?.message || '保存失败，请检查后端服务'
  }
}

const gotoJournal = () => {
  router.push('/journal')
}
</script>

<style scoped>
.page-shell {
  padding: 24px;
  max-width: 1440px;
  margin: 0 auto;
}
.page-header h1 {
  margin: 0 0 20px;
  font-size: 28px;
}
.page-content {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 0.95fr);
  gap: 24px;
  align-items: start;
}
.planner-card,
.result-card {
  background: #ffffff;
  border-radius: 24px;
  padding: 24px;
  box-shadow: 0 12px 32px rgba(82, 92, 122, 0.08);
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
label {
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 14px;
  color: #4b4b4b;
}
.full-width {
  grid-column: span 2;
}
input,
select,
textarea {
  border: 1px solid #dfe1e6;
  border-radius: 14px;
  padding: 12px 14px;
  font-size: 14px;
  outline: none;
  background: #fafafa;
}
textarea {
  resize: vertical;
}
.tag-select {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.tag-select button {
  border: 1px solid #dfe1e6;
  background: #f7f7f9;
  color: #555;
  border-radius: 999px;
  padding: 10px 14px;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease, color 0.2s ease, transform 0.1s ease;
}
.tag-select button:hover {
  background: #ffeeee;
}
.tag-select button:active {
  transform: translateY(1px);
}
.tag-active {
  border-color: #ff5f40;
  background: #ff5f40;
  color: #fff;
  box-shadow: 0 4px 12px rgba(255, 95, 64, 0.25);
}
.tag-active:hover {
  background: #e64c2e;
}
.action-row {
  margin-top: 22px;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.action-row button {
  border: none;
  border-radius: 16px;
  padding: 12px 18px;
  background: #ff9277;
  color: #fff;
  cursor: pointer;
  transition: transform 0.2s ease;
}
.action-row button:hover {
  transform: translateY(-1px);
}
.request-message {
  margin-top: 14px;
  padding: 12px 14px;
  border-radius: 14px;
  background: #fff1ef;
  color: #bf4f3e;
  line-height: 1.6;
  font-size: 14px;
}
.result-section,
.history-section {
  margin-bottom: 20px;
}
.day-carousel {
  margin-top: 12px;
}
.carousel-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.nav-btn {
  border: none;
  background: #ffe7de;
  color: #cc5736;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
}
.nav-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.carousel-index {
  font-size: 13px;
  color: #6b6b6b;
}
.card-stack {
  position: relative;
  min-height: 320px;
  margin-top: 10px;
  perspective: 1200px;
}
.stack-card {
  position: absolute;
  inset: 0;
  transition: transform 0.35s ease, opacity 0.25s ease;
  opacity: 0;
  pointer-events: none;
}
.stack-card.active {
  opacity: 1;
  pointer-events: auto;
  transform: translateY(0) rotate(0deg) scale(1);
  z-index: 3;
}
.stack-card.behind-left {
  opacity: 0.85;
  transform: translateX(-18px) translateY(16px) rotate(-6deg) scale(0.96);
  z-index: 2;
}
.stack-card.behind-right {
  opacity: 0.85;
  transform: translateX(18px) translateY(16px) rotate(6deg) scale(0.96);
  z-index: 2;
}
.stack-card.far {
  opacity: 0;
  transform: translateY(30px) scale(0.9);
  z-index: 1;
}
.stack-card-inner {
  width: 100%;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 0.35s ease;
}
.stack-card-inner.flipped {
  transform: rotateY(180deg);
}
.card-face {
  position: absolute;
  inset: 0;
  background: #fff8f5;
  border: 1px solid #f2d9cf;
  border-radius: 18px;
  padding: 16px 18px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.6);
  backface-visibility: hidden;
  overflow-y: auto;
}
.card-back {
  transform: rotateY(180deg);
  background: #fff3ec;
}
.flip-btn {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 5;
  border: none;
  background: #ff8a6a;
  color: white;
  border-radius: 999px;
  padding: 6px 10px;
  font-size: 12px;
  cursor: pointer;
}
.card-face h3 {
  margin: 0 0 12px;
  color: #bf4c32;
}
.day-line {
  margin-bottom: 8px;
  line-height: 1.6;
  color: #4f4f4f;
}
.back-label {
  margin: 0 0 8px;
  color: #b05a3d;
  font-size: 13px;
  font-weight: 600;
}
.tips-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 8px;
}
.tip-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.7);
  border-radius: 12px;
  border-left: 3px solid #f4a07a;
}
.tip-bullet {
  color: #e28668;
  font-size: 14px;
  flex-shrink: 0;
  margin-top: 2px;
}
.tip-text {
  font-size: 13px;
  color: #4f463f;
  line-height: 1.5;
}
.dot-row {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: 12px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #e7e7e7;
}
.dot.active {
  background: #ff7a5a;
}
.empty-state {
  padding: 24px 12px;
  color: #7d7d7d;
  text-align: center;
  background: #f7f7f8;
  border-radius: 16px;
  margin-top: 12px;
}
.history-hint {
  padding: 12px 14px;
  background: #f9f7ef;
  border-radius: 14px;
  color: #8d7f76;
  font-size: 14px;
  line-height: 1.6;
}
</style>
