const baseUrl = import.meta.env.VITE_API_BASE_URL || ''

const request = async (path, body) => {
  const url = `${baseUrl}${path}`
  const payload = body ?? {}

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 60000)  // 60 秒超时

  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: controller.signal
    })
    clearTimeout(timer)

    const contentType = response.headers.get('content-type') || ''
    const text = await response.text()
    let data = null

    if (text) {
      try {
        data = JSON.parse(text)
      } catch {
        data = text
      }
    }

    if (!response.ok) {
      const msg = typeof data === 'object' && data !== null
        ? (data.error || data.message || 'request failed')
        : (data || 'request failed')
      const error = new Error(msg)
      error.status = response.status
      error.data = data
      throw error
    }

    return data
  } catch (err) {
    clearTimeout(timer)
    if (err.name === 'AbortError') {
      const timeoutError = new Error('请求超时，请稍后重试')
      timeoutError.status = 408
      console.error('❌', url, timeoutError.message)
      throw timeoutError
    }

    console.error('❌', url, err.message)
    throw err
  }
}

export const generateTrip = (params) => request('/api/trip/generate', params)
export const generateJournal = (params) => request('/api/journal/generate-full', params)
export const sendChat = (msg, context) => request('/api/chat', { message: msg, tripContext: context })
export const register = (name, password) => request('/api/register', { name, password })
export const login = (name, password) => request('/api/login', { name, password })

// ★ 历史记录相关
export const saveTripToHistory = (params) => request('/api/trip/save', params)
export const saveJournalToTrip = (params) => request('/api/trip/save-journal', params)
export const listUserTrips = (params) => request('/api/trip/list', params)
export const deleteTrip = (params) => request('/api/trip/delete', params)


