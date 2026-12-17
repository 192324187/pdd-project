const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export type ApiResponse<T = unknown> = {
  success: boolean
  module?: string
  data?: T
  voice_response?: string
  speech_fallback?: string
  error?: { code?: string; message?: string } | null
  history_id?: string
}

export function getToken(): string {
  return localStorage.getItem('smartVisionToken') || ''
}

export function setToken(token: string) {
  localStorage.setItem('smartVisionToken', token)
}

export function getRefreshToken(): string {
  return localStorage.getItem('smartVisionRefreshToken') || ''
}

export function setRefreshToken(token: string) {
  localStorage.setItem('smartVisionRefreshToken', token)
}

export function clearSession() {
  localStorage.removeItem('smartVisionToken')
  localStorage.removeItem('smartVisionRefreshToken')
  localStorage.removeItem('smartVisionUid')
  localStorage.removeItem('smartVisionEmail')
  localStorage.removeItem('smartVisionName')
}

export function getUserId(): string {
  return localStorage.getItem('smartVisionUid') || ''
}

function saveIdentity(result: { uid: string; email?: string; display_name?: string }) {
  localStorage.setItem('smartVisionUid', result.uid)
  if (result.email) localStorage.setItem('smartVisionEmail', result.email)
  else localStorage.removeItem('smartVisionEmail')
  if (result.display_name) localStorage.setItem('smartVisionName', result.display_name)
  else localStorage.removeItem('smartVisionName')
}

async function parseResponse(response: Response) {
  const body = await response.json().catch(() => ({ success: false, voice_response: 'The backend returned an invalid response.' }))
  if (!response.ok) {
    const detail = typeof body.detail === 'string'
      ? body.detail
      : Array.isArray(body.detail)
        ? body.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join('. ')
        : body.detail?.message
    throw new Error(detail || body.error?.message || body.voice_response || `Request failed (${response.status})`)
  }
  return body
}

let refreshPromise: Promise<string | null> | null = null

async function tryRefreshToken(): Promise<string | null> {
  const refresh = getRefreshToken()
  if (!refresh) return null
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_URL}/api/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refresh }),
    })
      .then(async res => {
        if (!res.ok) return null
        const data = await res.json().catch(() => null)
        if (!data?.id_token) return null
        setToken(data.id_token)
        if (data.refresh_token) setRefreshToken(data.refresh_token)
        return data.id_token as string
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

export async function apiRequest<T = unknown>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(options.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  const response = await fetch(`${API_URL}${path}`, { ...options, headers })
  const isAuthEndpoint = path.startsWith('/api/auth/login') || path.startsWith('/api/auth/register') || path.startsWith('/api/auth/refresh') || path.startsWith('/api/auth/password-reset')
  if (response.status === 401 && token && !isAuthEndpoint) {
    const newToken = await tryRefreshToken()
    if (newToken) {
      const retryHeaders = new Headers(options.headers)
      retryHeaders.set('Authorization', `Bearer ${newToken}`)
      if (options.body && !(options.body instanceof FormData) && !retryHeaders.has('Content-Type')) {
        retryHeaders.set('Content-Type', 'application/json')
      }
      const retried = await fetch(`${API_URL}${path}`, { ...options, headers: retryHeaders })
      return parseResponse(retried)
    }
    clearSession()
    if (window.location.pathname !== '/login') {
      window.location.assign('/login')
    }
  }
  return parseResponse(response)
}

export async function apiUpload<T = unknown>(path: string, file: Blob, fields: Record<string, string | boolean> = {}): Promise<ApiResponse<T>> {
  const form = new FormData()
  form.append('file', file, 'capture.jpg')
  Object.entries(fields).forEach(([key, value]) => form.append(key, String(value)))
  return apiRequest<ApiResponse<T>>(path, { method: 'POST', body: form })
}

export async function login(email: string, password: string) {
  const result = await apiRequest<{ success: boolean; uid: string; id_token: string; refresh_token?: string; email?: string; display_name?: string }>(
    '/api/auth/login',
    { method: 'POST', body: JSON.stringify({ email, password }) },
  )
  setToken(result.id_token)
  if (result.refresh_token) setRefreshToken(result.refresh_token)
  saveIdentity({ ...result, email: result.email || email })
  return result
}

export async function register(email: string, password: string, displayName: string) {
  const result = await apiRequest<{ success: boolean; uid: string; id_token: string; refresh_token?: string; email?: string; display_name?: string }>(
    '/api/auth/register',
    { method: 'POST', body: JSON.stringify({ email, password, display_name: displayName }) },
  )
  setToken(result.id_token)
  if (result.refresh_token) setRefreshToken(result.refresh_token)
  saveIdentity({ ...result, email: result.email || email, display_name: result.display_name || displayName })
  return result
}

export async function resetPassword(email: string) {
  return apiRequest<{ success: boolean; message: string }>(
    '/api/auth/password-reset',
    { method: 'POST', body: JSON.stringify({ email }) },
  )
}

export async function captureVisibleFrame(video?: HTMLVideoElement | null, maxSide = 0): Promise<Blob> {
  const source = video || document.querySelector<HTMLVideoElement>('.camera-preview video')
  if (!source || !source.videoWidth || !source.videoHeight) {
    throw new Error('Activate the camera before starting a live scan.')
  }
  const scale = maxSide > 0 ? Math.min(1, maxSide / Math.max(source.videoWidth, source.videoHeight)) : 1
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(source.videoWidth * scale))
  canvas.height = Math.max(1, Math.round(source.videoHeight * scale))
  const context = canvas.getContext('2d')
  if (!context) throw new Error('Unable to capture from the camera.')
  context.drawImage(source, 0, 0, canvas.width, canvas.height)
  return new Promise((resolve, reject) => {
    canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Unable to capture an image.')), 'image/jpeg', 0.85)
  })
}
