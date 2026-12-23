<template>
  <div class="page-shell">
    <div class="page-header">
      <h1>📝 生成旅行手账</h1>
    </div>

    <div class="page-content journal-layout">
      <!-- ==================== 左侧：输入面板 ==================== -->
      <div class="journal-card">
        <!-- 照片上传 -->
        <div class="upload-panel" @click="triggerUpload">
          <input
            ref="fileInput"
            type="file"
            accept="image/*"
            multiple
            @change="handleFiles"
            hidden
          />
          <div class="upload-inner">
            <div>📷 点击上传照片（最多 3 张）</div>
            <div class="upload-hint">支持拖拽 / 点击选择</div>
          </div>
        </div>

        <!-- 照片列表 + 拍摄地描述 -->
        <div class="photo-editor-list" v-if="photos.length">
          <div v-for="(item, index) in photos" :key="index" class="photo-editor-row">
            <div class="thumb-item">
              <img :src="item.url" alt="photo preview" />
              <button class="delete-btn" @click.stop="removePhoto(index)">✕</button>
            </div>
            <input
              v-model="item.location"
              class="photo-location-input"
              placeholder="这张照片是在哪里拍的？"
            />
          </div>
        </div>

        <!-- 风格选择 -->
        <div class="style-options">
          <span class="section-label">🎨 背景风格</span>
          <div class="style-btn-group">
            <button
              v-for="styleName in styleChoices"
              :key="styleName"
              :class="{ selected: selectedStyle === styleName }"
              @click="selectedStyle = styleName"
              type="button"
            >
              {{ styleName }}
            </button>
          </div>
        </div>
       
       
        <!-- 🆕 字体选择 -->
<div class="style-options">
  <span class="section-label">🖋 时间轴字体</span>
  <div class="style-btn-group">
    <button
      v-for="font in fontChoices"
      :key="font.value"
      :class="{ selected: selectedFont === font.value }"
      @click="selectedFont = font.value"
      type="button"
    >
      {{ font.label }}
    </button>
  </div>
</div>


        <!-- 操作按钮 -->
                <div class="action-row">
          <button @click="generateJournal" :disabled="loading">
            {{ loading ? '⏳ AI 生成中...' : '✨ AI 生成手账' }}
          </button>
          <button @click="refreshJournal" :disabled="loading">🔄 换一版</button>
          <button @click="exportImage" :disabled="!bgUrl">📥 导出照片</button>
          <button @click="saveJournal" :disabled="!journalTitle && !bgUrl">💾 保存手账</button>
        </div>

        <!-- 状态提示 -->
        <div class="status-box" v-if="statusMsg">
          <div :class="['status-text', statusType]">{{ statusMsg }}</div>
        </div>
      </div>

      <!-- ==================== 右侧：手账预览区 ==================== -->
      <div class="preview-card">
        <div class="journal-preview" ref="previewRef">
          <!--
            第0层（最底）：硅基流动 Qwen/Qwen-Image 生成的背景图
            调用链：前端 → /api/journal/generate-full → generate_background_image()
            → SiliconFlow API → 返回 1140×1472 手账背景
          -->
          <div
            class="journal-bg"
            :style="{ backgroundImage: bgUrl ? `url(${bgUrl})` : '' }"
          >
            <!-- 背景图未生成时的占位提示 -->
            <div v-if="!bgUrl && !loading" class="bg-placeholder">
              <span class="placeholder-icon">🎨</span>
              <span class="placeholder-text">点击「AI 生成手账」<br/>自动生成背景图</span>
            </div>
          </div>

          <div
            class="journal-content"
            :style="{ '--timeline-font': fontFamilyMap[selectedFont] }"
          >
                        <!-- 🆕 AI 生成的总结标题 -->
                        <h2
              v-if="journalTitle"
              class="journal-title"
              contenteditable="true"
              @input="onTitleInput"
              @compositionstart="onCompositionStart"
              @compositionend="onTitleInput"
            >{{ journalTitle }}</h2>

            <div
              v-for="(item, index) in photos"
              :key="index"
              class="photo-timeline-row"
            >
              <img :src="item.url" class="journal-photo" />

              <div class="timeline-node">
                <span
                  class="timeline-time"
                  :contenteditable="true"
                  @input="(e) => onTimelineInput(e, index, 'time')"
                  @compositionstart="onCompositionStart"
                  @compositionend="(e) => onTimelineInput(e, index, 'time')"
                >{{ timelineEntries[index]?.time }}</span>
                <p
                  class="timeline-text"
                  :contenteditable="true"
                  @input="(e) => onTimelineInput(e, index, 'text')"
                  @compositionstart="onCompositionStart"
                  @compositionend="(e) => onTimelineInput(e, index, 'text')"
                >{{ timelineEntries[index]?.text }}</p>
                <span class="timeline-caption" v-if="timelineEntries[index]?.caption">
                  📍 {{ timelineEntries[index].caption }}
                </span>
              </div>
            </div>

            <!-- 心情文字（DeepSeek 生成，可编辑） -->
            <div
              ref="moodEditor"
              class="journal-mood"
              contenteditable="true"
              @input="onMoodInput"
              @compositionstart="onCompositionStart"
              @compositionend="onMoodInput"
            >{{ moodText }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import html2canvas from 'html2canvas'
import { generateJournal as apiGenerateJournal, saveJournalToTrip, listUserTrips } from '../utils/api'
import { getUserId } from '../utils/auth'
import {
  saveJournalPhotos,
  loadJournalPhotos,
  saveJournalBgUrl,
  loadJournalBgUrl,
  saveJournalTitle,
  loadJournalTitle,
  saveJournalMood,
  loadJournalMood,
  saveJournalTimeline,
  loadJournalTimeline,
  saveJournalStyle,
  loadJournalStyle,
  saveJournalFont,
  loadJournalFont,
} from '../utils/appStore'

// ==================== 响应式数据（★从 localStorage 恢复） ====================

// 照片列表：{ url, location } —— location 是用户输入的拍摄地
const photos = ref(loadJournalPhotos())
const fileInput = ref(null)
const previewRef = ref(null)
const moodEditor = ref(null)

// 风格
const selectedStyle = ref(loadJournalStyle())
const styleChoices = ['杂志风', '小清新', '复古风']

// 时间轴字体
const selectedFont = ref(loadJournalFont())
const fontChoices = [
  { label: '楷体', value: 'kaiti' },
  { label: '手写体', value: 'script' },
  { label: '宋体', value: 'songti' },
  { label: '默认', value: 'default' },
]
const fontFamilyMap = {
  kaiti:  "'STKaiti', 'KaiTi', '楷体', serif",
  script: "'Segoe Script', 'Apple Chancery', 'Comic Sans MS', cursive",
  songti: "'STSong', 'SimSun', '宋体', serif",
  default: "'PingFang SC', 'Microsoft YaHei', sans-serif",
}

// 预览区数据（★从 localStorage 恢复）
const bgUrl = ref(loadJournalBgUrl())
const journalTitle = ref(loadJournalTitle())
const moodText = ref(loadJournalMood())
const timelineEntries = ref(loadJournalTimeline())

// ★ 自动持久化
watch(photos, (val) => { saveJournalPhotos(val) }, { deep: true })
watch(selectedStyle, (val) => { saveJournalStyle(val) })
watch(selectedFont, (val) => { saveJournalFont(val) })
watch(bgUrl, (val) => { saveJournalBgUrl(val) })
watch(journalTitle, (val) => { saveJournalTitle(val) })
watch(moodText, (val) => { saveJournalMood(val) })
watch(timelineEntries, (val) => { saveJournalTimeline(val) }, { deep: true })

// 状态
const loading = ref(false)
const statusMsg = ref('')
const statusType = ref('info') // 'info' | 'success' | 'error'

// ==================== 照片操作 ====================

const triggerUpload = () => {
  fileInput.value?.click()
}

const handleFiles = (event) => {
  const files = Array.from(event.target.files || [])
  const remaining = 3 - photos.value.length
  if (remaining <= 0) {
    showStatus('最多上传 3 张照片', 'error')
    event.target.value = ''
    return
  }
  files.slice(0, remaining).forEach((file) => {
    photos.value.push({
      url: URL.createObjectURL(file),
      location: '', // 用户稍后填写「在哪里拍的」
    })
  })
  event.target.value = ''
}

const removePhoto = (index) => {
  photos.value.splice(index, 1)
}

// ==================== Base64 转换 ====================

const buildPhotoBase64List = async () => {
  return Promise.all(
    photos.value.map(async (item) => {
      if (item.url.startsWith('data:')) return item.url
      const blob = await fetch(item.url).then((r) => r.blob())
      return new Promise((resolve) => {
        const reader = new FileReader()
        reader.onloadend = () => resolve(reader.result)
        reader.readAsDataURL(blob)
      })
    })
  )
}

// ==================== 状态提示 ====================

const showStatus = (msg, type = 'info') => {
  statusMsg.value = msg
  statusType.value = type
  if (type === 'success' || type === 'error') {
    setTimeout(() => { statusMsg.value = '' }, 4000)
  }
}

// ==================== 调用后端 AI ====================

const generateJournal = async () => {
  // 读取行程上下文
  const tripText = localStorage.getItem('currentTrip') || ''
  const dest = localStorage.getItem('currentDest') || ''
  const days = Number(localStorage.getItem('currentDays')) || 3

  if (!tripText) {
    showStatus('请先在首页生成行程规划', 'error')
    return
  }
  if (!photos.value.length) {
    showStatus('请至少上传一张照片', 'error')
    return
  }

  loading.value = true
  showStatus(
    '⏳ AI 正在工作：时间轴和文案编写中...图片绘制中...请耐心等待，可能需要 20~40 秒',
    'info'
  )

  try {
    // 把用户输入的「拍摄地」拼进 tripText，让 DeepSeek 知道每张照片的背景
    const photoLocations = photos.value
      .map((p, i) => `照片${i + 1}拍摄于：${p.location || '未知地点'}`)
      .join('；')
    const enrichedTripText = tripText + '\n' + photoLocations

    const photoBase64List = await buildPhotoBase64List()

    // ============ 一次调用，后端并发执行两个 AI 任务 ============
    // 1. 硅基流动 Qwen/Qwen-Image → 1140×1472 手账背景图
    // 2. DeepSeek LLM → timeline + moodText + photoCaptions
    const response = await apiGenerateJournal({
      destination: dest,
      days,
      tripText: enrichedTripText, // 包含照片拍摄地信息
      style: selectedStyle.value,
      photoBase64List,
    })

    console.log('📦 /api/journal/generate-full 返回:', response)

    // ----- 背景图 -----
    if (response?.backgroundUrl) {
      bgUrl.value = response.backgroundUrl
      console.log('🖼️ 硅基流动背景图:', bgUrl.value)
    } else {
      console.warn('⚠️ backgroundUrl 为 null（请确认 .env 中 SILICONFLOW_API_KEY 已设置）')
      showStatus('背景图生成失败：请检查 SILICONFLOW_API_KEY 是否配置', 'error')
    }

    // ----- 手账数据（DeepSeek 生成） -----
    const journalData = response?.journalData

    if (!journalData || journalData.error) {
      showStatus(journalData?.error || 'AI 手账数据生成失败', 'error')
      return
    }

    // 时间轴：后端字段 label→time, desc→text, photoCaptions→caption
    if (journalData.timeline && Array.isArray(journalData.timeline)) {
      const captions = journalData.photoCaptions || []
      timelineEntries.value = journalData.timeline.map((item, index) => ({
        time: item.label || `Day${index + 1} 08:00`,
        text: item.desc || item.event || '旅行中的精彩瞬间。',
        caption: captions[index] || '',
      }))
    }

    // 心情文字
    if (journalData.moodText) {
      moodText.value = journalData.moodText
    }
    if (journalData.title) {
  journalTitle.value = journalData.title
}

    console.log('✅ timeline:', timelineEntries.value)
    console.log('✅ moodText:', moodText.value)

    showStatus('✅ 手账生成完成！时间轴和文案可点击编辑', 'success')
    await nextTick()
  } catch (err) {
    console.error('❌ 生成失败:', err)
    showStatus('生成失败：请确认后端已启动（python app.py）', 'error')
  } finally {
    loading.value = false
  }
}

const refreshJournal = async () => {
  await generateJournal()
}

// ==================== 导出照片 ====================

const exportImage = async () => {
  if (!previewRef.value) {
    showStatus('没有可导出的手账内容', 'error')
    return
  }

  showStatus('📸 正在生成高清照片...', 'info')

  try {
    // 1. 先将预览区截图到 Canvas
    const canvas = await html2canvas(previewRef.value, {
      useCORS: true,        // 处理跨域背景图（SiliconFlow CDN）
      allowTaint: false,
      scale: 2,             // 2 倍分辨率，保证导出清晰
      backgroundColor: '#ffffff',
    })

    // 2. Canvas → Blob → 触发下载
    canvas.toBlob((blob) => {
      if (!blob) {
        showStatus('导出失败，请重试', 'error')
        return
      }
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `旅行手账_${new Date().toLocaleDateString('zh-CN')}.png`
      a.click()
      URL.revokeObjectURL(url)
      showStatus('✅ 照片已导出！', 'success')
    }, 'image/png')
  } catch (err) {
    console.error('❌ 导出图片失败:', err)
    showStatus('导出失败：可能是背景图跨域，请确认 CDN 支持 CORS', 'error')
  }
}


// ==================== 用户编辑（contenteditable 双向绑定，支持 IME 输入法） ====================

/** 当前是否处于 IME 组合输入状态（如拼音选词中） */
let isComposing = false

const onCompositionStart = () => {
  isComposing = true
}

/**
 * 标题输入处理：IME 组合期间不更新数据，否则拼音会混入中文
 */
const onTitleInput = (e) => {
  if (isComposing) return
  isComposing = false
  journalTitle.value = e.target.innerText
}

/**
 * 时间轴字段输入处理
 */
const onTimelineInput = (e, index, field) => {
  if (isComposing) return
  isComposing = false
  if (timelineEntries.value[index]) {
    timelineEntries.value[index][field] = e.target.innerText
  }
}

/**
 * 心情文字输入处理
 */
const onMoodInput = (e) => {
  if (isComposing) return
  isComposing = false
  moodText.value = e.target.innerText
}

// ==================== 保存手账到历史记录 ====================

/** 查找最近一次匹配的行程记录 ID（用于关联保存手账） */
const findMatchingTripId = async (userId, dest) => {
  try {
    const response = await listUserTrips({ user_id: userId })
    if (!response?.success || !Array.isArray(response.trips)) return null
    // 找同一目的地的最新一条记录
    const match = response.trips.find((t) => t.destination === dest)
    return match?.id || null
  } catch {
    return null
  }
}

const saveJournal = async () => {
  if (!journalTitle.value && !bgUrl.value) {
    showStatus('没有可保存的手账内容', 'error')
    return
  }

  const userId = getUserId()
  if (!userId) {
    showStatus('请先登录', 'error')
    return
  }

  showStatus('正在保存手账...', 'info')

    // ★ 先用 html2canvas 截图预览区，生成 Base64 图片
  let imageBase64 = null
  if (previewRef.value) {
    try {
      const canvas = await html2canvas(previewRef.value, {
        useCORS: true,
        allowTaint: false,
        scale: 2,
        backgroundColor: '#ffffff',
      })
      imageBase64 = canvas.toDataURL('image/png')
    } catch (err) {
      console.warn('截图手账失败，不影响保存:', err)
    }
  }

  // 构建手账数据（含截图图片）
  const journalData = {
    title: journalTitle.value,
    moodText: moodText.value,
    timeline: timelineEntries.value,
    bgUrl: bgUrl.value,
    image: imageBase64, // ★ 手账截图图片（Base64）
  }

  // 尝试找到关联的行程记录 ID
  const dest = localStorage.getItem('currentDest') || ''
  const tripId = await findMatchingTripId(userId, dest)

  if (tripId) {
    try {
      const response = await saveJournalToTrip({
        tripId,
        journalData,
      })
      if (response?.success) {
        showStatus('✅ 手账已保存到历史记录！', 'success')
      } else {
        showStatus(response?.error || '保存失败', 'error')
      }
    } catch (err) {
      showStatus(err?.message || '保存失败', 'error')
    }
  } else {
    // 没有找到匹配的行程，先保存行程再保存手账
    showStatus('未找到关联行程，请先在行程规划页保存行程', 'error')
  }
}
</script>

<style scoped>
/* ========== 页面布局 ========== */
.page-shell {
  padding: 28px;
}
.page-header h1 {
  margin: 0 0 20px;
  font-size: 28px;
}
.page-content {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 24px;
  align-items: start;
}

/* ========== 卡片 ========== */
.journal-card,
.preview-card {
  background: #ffffff;
  border-radius: 24px;
  padding: 24px;
  box-shadow: 0 12px 32px rgba(82, 92, 122, 0.08);
}
.preview-card {
  display: flex;
  justify-content: center;
}

/* ========== 上传区域 ========== */
.upload-panel {
  border: 2px dashed #d3d3d8;
  border-radius: 22px;
  min-height: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  text-align: center;
  color: #7e7e7e;
  transition: border-color 0.2s, background 0.2s;
}
.upload-panel:hover {
  border-color: #ff9277;
  background: #fffaf8;
}
.upload-inner {
  display: grid;
  gap: 8px;
}
.upload-hint {
  font-size: 13px;
  color: #b0b0b0;
}

/* ========== 照片编辑列表 ========== */
.photo-editor-list {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.photo-editor-row {
  display: flex;
  align-items: center;
  gap: 12px;
}
.thumb-item {
  position: relative;
  width: 80px;
  height: 80px;
  border-radius: 16px;
  overflow: hidden;
  background: #f4f4f8;
  flex-shrink: 0;
}
.thumb-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.delete-btn {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 22px;
  height: 22px;
  border: none;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  border-radius: 50%;
  cursor: pointer;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.photo-location-input {
  flex: 1;
  border: 1px solid #e3e4e8;
  border-radius: 12px;
  padding: 10px 14px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
}
.photo-location-input:focus {
  border-color: #ff9277;
}
.photo-location-input::placeholder {
  color: #c0c0c0;
  font-size: 13px;
}

/* ========== 风格选择 ========== */
.style-options {
  margin-top: 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.section-label {
  font-size: 14px;
  font-weight: 600;
  color: #555;
}
.style-btn-group {
  display: flex;
  gap: 12px;
}
.style-btn-group button {
  flex: 1;
  border: 1px solid #e3e4e8;
  background: #fbfbfc;
  border-radius: 16px;
  padding: 14px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}
.style-btn-group button:hover {
  border-color: #ff8c75;
}
.selected {
  border-color: #ff8c75 !important;
  background: #fff0eb !important;
  font-weight: 600;
}

/* ========== 操作按钮 ========== */
.action-row {
  margin-top: 20px;
  display: flex;
  gap: 10px;
}
.action-row button {
  flex: 1;
  border: none;
  border-radius: 14px;
  padding: 12px 14px;
  background: #ff9277;
  color: #fff;
  cursor: pointer;
  font-size: 14px;
  transition: opacity 0.2s;
}
.action-row button:hover {
  opacity: 0.85;
}
.action-row button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ========== 状态提示 ========== */
.status-box {
  margin-top: 16px;
}
.status-text {
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 13px;
  line-height: 1.5;
}
.status-text.info {
  background: #f0f4ff;
  color: #4a6fa5;
}
.status-text.success {
  background: #f0fff4;
  color: #2d8a4e;
}
.status-text.error {
  background: #fff0f0;
  color: #d44;
}

/* ================================================================
   手账预览区 —— 三层叠加
   ================================================================ */
.journal-preview {
  position: relative;
  width: min(100%, 600px);
  aspect-ratio: 3 / 4;
  overflow: hidden;
  background: #fff;
  border-radius: 28px;
  box-shadow: 0 18px 40px rgba(82, 92, 122, 0.14);
}

/* ----- 第0层：硅基流动 AI 背景图 ----- */
.journal-bg {
  position: absolute;
  inset: 0;
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  z-index: 0;
  background-color: #f8efe8;
}
.bg-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background: #faf7f3;
}
.placeholder-icon {
  font-size: 48px;
}
.placeholder-text {
  font-size: 15px;
  color: #b0a89e;
  text-align: center;
  line-height: 1.6;
}

/* ----- 第1层 + 第2层 ----- */
.journal-content {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
  padding: 18px;
  overflow-y: auto;
}

.journal-title {
  margin: 0 0 10px 0;
  padding: 4px 8px;
  font-size: 20px;
  font-weight: 800;
  color: #4a3728;
  text-align: center;
  letter-spacing: 2px;
  outline: none;
  cursor: text;
  border-radius: 8px;
  line-height: 1.5;
  font-family: var(--timeline-font, 'PingFang SC', sans-serif);
}
.journal-title:focus {
  background: rgba(255, 200, 150, 0.3);
}

.photo-timeline-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  flex-shrink: 0;
}

/* 照片：拍立得效果 */
.journal-photo {
  width: 30%;
  max-height:180px;
  border: 5px solid white;
  border-radius: 10px;
  object-fit: cover;
  aspect-ratio: 3 / 4;
  box-shadow: 0 6px 14px rgba(70, 58, 48, 0.2);
  background: #f5efe8;
}

/* 时间轴节点：左侧竖线，可编辑 */
.timeline-node {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  border-left: 3px solid #f4a07a;
  padding: 6px 0 6px 10px;
  background: rgba(255, 255, 255, 0.82);
  border-radius: 0 12px 12px 0;
}
/* ========== 左右交错布局 ========== */

/* 偶数行：照片与时间轴左右交换 */
.photo-timeline-row:nth-child(even) {
  flex-direction: row-reverse;
}

/* 偶数行的时间轴：边框移到右侧，但保持文字左对齐（否则 contenteditable 输入会从右往左） */
.photo-timeline-row:nth-child(even) .timeline-node {
  border-left: none;
  border-right: 3px solid #f4a07a;
  border-radius: 12px 0 0 12px;
  padding: 6px 10px 6px 0;
  text-align: left;
}
/* 偶数行的 caption 跟随视觉右移 */
.photo-timeline-row:nth-child(even) .timeline-caption {
  text-align: right;
}

.timeline-time {
  display: block;
  margin-bottom: 4px;
  font-weight: 700;
  font-size: 14px;
  color: #6b4f3b;
  outline: none;
  cursor: text;
  padding: 2px 4px;
  border-radius: 4px;
    font-family: var(--timeline-font, 'PingFang SC', sans-serif);
}
.timeline-time:focus {
  background: rgba(255, 200, 150, 0.3);
}
.timeline-text {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: #6f6862;
  outline: none;
  cursor: text;
  padding: 2px 4px;
  border-radius: 4px;
}
.timeline-text:focus {
  background: rgba(255, 200, 150, 0.3);
}
.timeline-caption {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: #a09890;
  font-style: italic;
}

/* 心情文字：可编辑 */
.journal-mood {
  margin-top: auto;
  min-height: 80px;
  padding: 14px 16px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 6px 16px rgba(82, 92, 122, 0.08);
  color: #4f463f;
  line-height: 1.7;
  outline: none;
  cursor: text;
  font-size: 14px;
}

/* ================================================================
   @media print
   ================================================================ */
@media print {
  body {
    background: white !important;
  }
  .page-shell {
    padding: 0;
  }
  .page-header,
  .journal-card,
  .style-options,
  .photo-editor-list,
  .upload-panel,
  .action-row,
  .status-box {
    display: none !important;
  }
  .page-content {
    display: block !important;
  }
  .preview-card {
    padding: 0 !important;
    box-shadow: none !important;
    background: transparent !important;
    border: none !important;
  }
  .journal-preview {
    width: 100%;
    max-width: 100%;
    aspect-ratio: 3 / 4;
    border-radius: 0;
    box-shadow: none;
    margin: 0 auto;
    page-break-inside: avoid;
  }
  .journal-content {
    padding: 20px;
  }
  .timeline-time,
  .timeline-text,
  .journal-mood {
    cursor: default;
  }
  .bg-placeholder {
    display: none !important;
  }
}
</style>
