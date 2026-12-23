/**
 * 全局应用状态 —— 基于 localStorage 的共享存储
 *
 * 作用：在页面/组件切换时保持数据不丢失
 * 清除时机：只有当用户在 TripPlan 页修改了初始输入并重新生成行程时，
 *          手账和聊天数据才会被重置（调用 clearDependentData）。
 */

// ==================== 存储键名常量 ====================

const KEYS = {
    // --- 行程规划页 (TripPlan) ---
  TRIP_FORM: 'app_trip_form',           // 表单输入：dest, days, preferences, budget, month, companion, notes
  TRIP_RESULT: 'app_trip_result',       // 生成的行程文本
  TRIP_CARD_INDEX: 'app_trip_card_index', // 当前卡片索引

  // --- 旅行手账页 (Journal) ---
  JOURNAL_PHOTOS: 'app_journal_photos', // 照片列表（含 base64/url + location）
  JOURNAL_BG_URL: 'app_journal_bg_url', // 硅基流动生成的背景图 URL
  JOURNAL_TITLE: 'app_journal_title',   // AI 生成的标题
  JOURNAL_MOOD: 'app_journal_mood',     // 心情文字
  JOURNAL_TIMELINE: 'app_journal_timeline', // 时间轴条目
  JOURNAL_STYLE: 'app_journal_style',   // 选择的风格
  JOURNAL_FONT: 'app_journal_font',     // 选择的字体

  // --- 智能问答页 (Chat) ---
  CHAT_MESSAGES: 'app_chat_messages',   // 聊天消息列表
}

// ==================== 通用读写 ====================

function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch (e) {
    console.warn(`[appStore] 保存 ${key} 失败:`, e)
  }
}

function load(key, defaultValue = null) {
  try {
    const raw = localStorage.getItem(key)
    if (raw === null) return defaultValue
    return JSON.parse(raw)
  } catch (e) {
    console.warn(`[appStore] 读取 ${key} 失败:`, e)
    return defaultValue
  }
}

function remove(key) {
  localStorage.removeItem(key)
}

function has(key) {
  return localStorage.getItem(key) !== null
}

// ==================== 行程规划 (TripPlan) ====================

export function saveTripForm(form) {
  save(KEYS.TRIP_FORM, form)
}

export function loadTripForm(defaultValue = {
  dest: '',
  days: 3,
  preferences: [],
  budget: 3000,
  month: '',
  companion: '',
  notes: '',
}) {
  return load(KEYS.TRIP_FORM, defaultValue)
}

export function saveTripResult(text) {
  save(KEYS.TRIP_RESULT, text)
}

export function loadTripResult() {
  return load(KEYS.TRIP_RESULT, '')
}

export function saveTripCardIndex(index) {
  save(KEYS.TRIP_CARD_INDEX, index)
}

export function loadTripCardIndex() {
  return load(KEYS.TRIP_CARD_INDEX, 0)
}

// ==================== 旅行手账 (Journal) ====================

export function saveJournalPhotos(photos) {
  // 只保存 location，不保存完整的 url/blob，避免 localStorage 撑爆
  // 但为了恢复界面，保存缩略信息 + location
  const slim = photos.map((p) => ({
    // 如果 url 是 data: 开头（已转 base64）则存，否则存标记
    url: p.url.startsWith('data:') ? p.url : '',
    location: p.location || '',
    _hasFile: !p.url.startsWith('data:'), // 表示来自文件上传，需要重新读取
  }))
  save(KEYS.JOURNAL_PHOTOS, slim)
}

export function loadJournalPhotos() {
  return load(KEYS.JOURNAL_PHOTOS, [])
}

export function saveJournalBgUrl(url) {
  save(KEYS.JOURNAL_BG_URL, url || '')
}

export function loadJournalBgUrl() {
  return load(KEYS.JOURNAL_BG_URL, '')
}

export function saveJournalTitle(title) {
  save(KEYS.JOURNAL_TITLE, title || '')
}

export function loadJournalTitle() {
  return load(KEYS.JOURNAL_TITLE, '')
}

export function saveJournalMood(text) {
  save(KEYS.JOURNAL_MOOD, text)
}

export function loadJournalMood(defaultValue = '在旅途中，记录每一个惊喜与感动。') {
  return load(KEYS.JOURNAL_MOOD, defaultValue)
}

export function saveJournalTimeline(entries) {
  save(KEYS.JOURNAL_TIMELINE, entries)
}

export function loadJournalTimeline(defaultValue = [
  { time: 'Day 1 08:00', text: '初见目的地，带着好奇出发。', caption: '' },
  { time: 'Day 2 14:30', text: '漫步老街，感受当地风情。', caption: '' },
  { time: 'Day 3 19:00', text: '在海边挥洒自由时光。', caption: '' },
]) {
  return load(KEYS.JOURNAL_TIMELINE, defaultValue)
}

export function saveJournalStyle(style) {
  save(KEYS.JOURNAL_STYLE, style)
}

export function loadJournalStyle(defaultValue = '杂志风') {
  return load(KEYS.JOURNAL_STYLE, defaultValue)
}

export function saveJournalFont(font) {
  save(KEYS.JOURNAL_FONT, font)
}

export function loadJournalFont(defaultValue = 'kaiti') {
  return load(KEYS.JOURNAL_FONT, defaultValue)
}

// ==================== 智能问答 (Chat) ====================

export function saveChatMessages(messages) {
  save(KEYS.CHAT_MESSAGES, messages)
}

export function loadChatMessages(defaultValue = [
  { role: 'ai', text: '欢迎使用智能旅行问答，试试问我："适合 5 月去日本哪里？"' },
]) {
  return load(KEYS.CHAT_MESSAGES, defaultValue)
}

// ==================== 清除逻辑 ====================

/**
 * 清除手账和聊天数据 —— 当用户在 TripPlan 修改了初始输入并重新生成行程时调用
 * 保留 TripPlan 自身的数据
 */
export function clearDependentData() {
  remove(KEYS.JOURNAL_PHOTOS)
  remove(KEYS.JOURNAL_BG_URL)
  remove(KEYS.JOURNAL_TITLE)
  remove(KEYS.JOURNAL_MOOD)
  remove(KEYS.JOURNAL_TIMELINE)
  remove(KEYS.JOURNAL_STYLE)
  remove(KEYS.JOURNAL_FONT)
  remove(KEYS.CHAT_MESSAGES)
}

/** 清除所有应用数据（退出登录时用） */
export function clearAll() {
  Object.values(KEYS).forEach((key) => remove(key))
}

export default {
  saveTripForm,
  loadTripForm,
  saveTripResult,
  loadTripResult,
  saveTripCardIndex,
  loadTripCardIndex,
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
  saveChatMessages,
  loadChatMessages,
  clearDependentData,
  clearAll,
}
