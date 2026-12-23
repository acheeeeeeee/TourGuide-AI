<template>
  <div class="page-shell">
    <div class="page-header">
      <h1>📂 历史记录</h1>
      <p class="page-subtitle">查看所有已保存的行程和手账</p>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <span class="loading-spinner">⏳</span>
      <span>正在加载历史记录...</span>
    </div>

    <!-- 错误提示 -->
    <div v-else-if="errorMsg" class="error-box">{{ errorMsg }}</div>

    <!-- 空状态 -->
    <div v-else-if="!trips.length" class="empty-state">
      <div class="empty-icon">📭</div>
      <p>还没有保存过行程记录</p>
      <p class="empty-hint">在「行程规划」页点击「💾 保存」按钮即可将行程保存到此处</p>
    </div>

    <!-- 历史列表 -->
    <div v-else class="history-list">
      <div
        v-for="trip in trips"
        :key="trip.id"
        class="history-card"
        @click="toggleExpand(trip.id)"
      >
        <!-- 卡片头部：概览信息 -->
        <div class="card-header">
          <div class="card-main-info">
            <h3 class="card-dest">{{ trip.destination }}</h3>
            <span class="card-meta">
              {{ trip.days }} 天 ·
              {{ trip.month ? trip.month + '月' : '' }}
              {{ trip.companion ? ' · ' + trip.companion : '' }}
              {{ trip.budget ? ' · ¥' + trip.budget : '' }}
            </span>
          </div>
          <div class="card-date">{{ formatDate(trip.created_at) }}</div>
          <button class="expand-btn" :class="{ expanded: expandedId === trip.id }">
            ▼
          </button>
        </div>

        <!-- 展开详情 -->
        <div v-if="expandedId === trip.id" class="card-detail">
          <!-- 偏好标签 -->
          <div v-if="trip.preference" class="detail-tags">
            <span v-for="tag in parsePrefs(trip.preference)" :key="tag" class="tag">
              {{ tag }}
            </span>
          </div>

          <!-- 备注 -->
          <div v-if="trip.notes" class="detail-notes">
            <span class="detail-label">📌 备注</span>
            <p>{{ trip.notes }}</p>
          </div>

          <!-- 行程内容 -->
          <div v-if="trip.raw_plan" class="detail-plan">
            <span class="detail-label">🗺 行程内容</span>
            <div class="plan-text">{{ trip.raw_plan }}</div>
          </div>

          <!-- 手账数据（有截图图片时显示图片，否则显示 JSON） -->
          <div v-if="trip.photos_json" class="detail-journal">
            <span class="detail-label">📝 手账数据</span>
            <template v-if="getJournalImage(trip.photos_json)">
              <img
                :src="getJournalImage(trip.photos_json)"
                alt="手账截图"
                class="journal-snapshot"
              />
            </template>
            <template v-else>
              <pre class="journal-json">{{ formatJson(trip.photos_json) }}</pre>
            </template>
          </div>

          <!-- 操作按钮 -->
          <div class="detail-actions">
            <button class="action-btn" @click.stop="loadIntoTrip(trip)">📂 加载到行程</button>
            <button class="action-btn" @click.stop="deleteTrip(trip.id)">🗑 删除</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { listUserTrips, deleteTrip as deleteTripApi } from '../utils/api'
import { getUserId } from '../utils/auth'
import {
  saveTripForm,
  saveTripResult,
} from '../utils/appStore'

const router = useRouter()

const trips = ref([])
const loading = ref(true)
const errorMsg = ref('')
const expandedId = ref(null)

const toggleExpand = (id) => {
  expandedId.value = expandedId.value === id ? null : id
}

const formatDate = (isoStr) => {
  if (!isoStr) return ''
  try {
    const d = new Date(isoStr)
    return d.toLocaleDateString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoStr
  }
}

const parsePrefs = (prefStr) => {
  if (!prefStr) return []
  return prefStr.split(',').filter(Boolean)
}

const formatJson = (jsonStr) => {
  if (!jsonStr) return ''
  try {
    const obj = typeof jsonStr === 'string' ? JSON.parse(jsonStr) : jsonStr
    return JSON.stringify(obj, null, 2)
  } catch {
    return jsonStr
  }
}

const getJournalImage = (jsonStr) => {
  if (!jsonStr) return null
  try {
    const obj = typeof jsonStr === 'string' ? JSON.parse(jsonStr) : jsonStr
    return obj?.image || null
  } catch {
    return null
  }
}

const loadIntoTrip = (trip) => {
  // 将历史行程的数据加载到 appStore 中，然后跳转到行程规划页
  const form = {
    dest: trip.destination || '',
    days: trip.days || 3,
    preferences: parsePrefs(trip.preference),
    budget: trip.budget || 3000,
    month: trip.month || '',
    companion: trip.companion || '',
    notes: trip.notes || '',
  }
  saveTripForm(form)
  saveTripResult(trip.raw_plan || '')

  // 保留旧键用于兼容
  if (trip.raw_plan) {
    localStorage.setItem('currentTrip', trip.raw_plan)
  }
  if (trip.destination) {
    localStorage.setItem('currentDest', trip.destination)
  }
  if (trip.days) {
    localStorage.setItem('currentDays', String(trip.days))
  }

  router.push('/trip')
}

const deleteTrip = async (tripId) => {
  // 确认删除
  if (!confirm('确定要删除此条历史记录吗？删除后不可恢复。')) {
    return
  }

  const userId = getUserId()
  if (!userId) {
    errorMsg.value = '请先登录后再操作'
    return
  }

  try {
    const response = await deleteTripApi({ tripId, user_id: userId })
    if (response?.success) {
      // 从列表中移除
      trips.value = trips.value.filter((t) => t.id !== tripId)
      // 如果删除了当前展开的记录，收起详情
      if (expandedId.value === tripId) {
        expandedId.value = null
      }
    } else {
      alert('删除失败：' + (response?.error || '未知错误'))
    }
  } catch (err) {
    console.error('[History] 删除失败:', err)
    alert('删除失败，请确认后端已启动')
  }
}

// 加载数据
onMounted(async () => {
  const userId = getUserId()
  if (!userId) {
    errorMsg.value = '请先登录后再查看历史记录'
    loading.value = false
    return
  }

  try {
    const response = await listUserTrips({ user_id: userId })
    if (response?.success && Array.isArray(response.trips)) {
      trips.value = response.trips
    } else {
      trips.value = []
    }
  } catch (err) {
    console.error('[History] 加载历史记录失败:', err)
    errorMsg.value = '加载历史记录失败，请确认后端已启动'
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-shell {
  padding: 28px;
  max-width: 960px;
  margin: 0 auto;
}
.page-header {
  margin-bottom: 24px;
}
.page-header h1 {
  margin: 0 0 8px;
  font-size: 28px;
}
.page-subtitle {
  margin: 0;
  color: #8d7f76;
  font-size: 14px;
}

/* 加载状态 */
.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 60px 0;
  color: #8d7f76;
  font-size: 16px;
}
.loading-spinner {
  font-size: 28px;
  animation: pulse 1s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

/* 错误 */
.error-box {
  padding: 16px 20px;
  background: #fff0f0;
  color: #d44;
  border-radius: 16px;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 80px 20px;
  background: #ffffff;
  border-radius: 24px;
  box-shadow: 0 12px 32px rgba(82, 92, 122, 0.08);
}
.empty-icon {
  font-size: 56px;
  margin-bottom: 16px;
}
.empty-state p {
  margin: 0 0 8px;
  color: #6f6259;
  font-size: 16px;
}
.empty-hint {
  color: #aa9e95 !important;
  font-size: 14px !important;
}

/* 历史卡片列表 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.history-card {
  background: #ffffff;
  border-radius: 20px;
  padding: 20px 24px;
  box-shadow: 0 8px 24px rgba(82, 92, 122, 0.06);
  cursor: pointer;
  transition: box-shadow 0.2s ease, transform 0.2s ease;
}
.history-card:hover {
  box-shadow: 0 12px 32px rgba(82, 92, 122, 0.12);
  transform: translateY(-1px);
}

/* 卡片头部 */
.card-header {
  display: flex;
  align-items: center;
  gap: 16px;
}
.card-main-info {
  flex: 1;
  min-width: 0;
}
.card-dest {
  margin: 0 0 4px;
  font-size: 18px;
  color: #352821;
}
.card-meta {
  font-size: 13px;
  color: #8d7f76;
}
.card-date {
  font-size: 12px;
  color: #b0a49b;
  white-space: nowrap;
}
.expand-btn {
  border: none;
  background: #f5efe8;
  color: #8d7f76;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 12px;
  transition: transform 0.2s ease;
  flex-shrink: 0;
}
.expand-btn.expanded {
  transform: rotate(180deg);
}

/* 展开详情 */
.card-detail {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #f0e8e0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.tag {
  padding: 4px 12px;
  border-radius: 999px;
  background: #fff0eb;
  color: #bf4c32;
  font-size: 12px;
}
.detail-label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: #6f6259;
  margin-bottom: 6px;
}
.detail-notes p {
  margin: 0;
  font-size: 14px;
  color: #4f463f;
  line-height: 1.6;
}
.plan-text {
  font-size: 14px;
  color: #4f463f;
  line-height: 1.7;
  white-space: pre-wrap;
  max-height: 300px;
  overflow-y: auto;
  padding: 12px;
  background: #fbf7f3;
  border-radius: 12px;
}
.journal-json {
  font-size: 12px;
  color: #5a5a5a;
  background: #f7f7f8;
  padding: 12px;
  border-radius: 12px;
  overflow-x: auto;
  max-height: 240px;
  line-height: 1.5;
}
.journal-snapshot {
  width: 100%;
  max-width: 400px;
  border-radius: 12px;
  box-shadow: 0 6px 18px rgba(82, 92, 122, 0.12);
  display: block;
  margin: 0 auto;
}

/* 操作按钮 */
.detail-actions {
  display: flex;
  gap: 10px;
}
.action-btn {
  border: none;
  border-radius: 12px;
  padding: 10px 18px;
  background: #ff9277;
  color: #fff;
  cursor: pointer;
  font-size: 13px;
  transition: opacity 0.2s;
}
.action-btn:hover {
  opacity: 0.85;
}
</style>
