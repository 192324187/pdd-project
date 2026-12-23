const DEFAULT_API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
const FALLBACK_API_URL = (import.meta.env.VITE_FALLBACK_API_URL || '').trim().replace(/\/$/, '')
const API_URL_STORAGE_KEY = 'smartVisionApiUrl'
let activeWorkingApiUrl = ''

export function isNativeAndroidApp(): boolean {
  const capWindow = window as Window & { Capacitor?: { isNativePlatform?: () => boolean; getPlatform?: () => string } }
  return Boolean(capWindow.Capacitor?.isNativePlatform?.() || capWindow.Capacitor?.getPlatform?.() === 'android')
}

export function getCustomApiUrl(): string {
  return (localStorage.getItem(API_URL_STORAGE_KEY) || '').trim().replace(/\/$/, '')
}

export function setCustomApiUrl(url: string) {
  const cleaned = url.trim().replace(/\/$/, '')
  activeWorkingApiUrl = ''
  if (cleaned) localStorage.setItem(API_URL_STORAGE_KEY, cleaned)
  else localStorage.removeItem(API_URL_STORAGE_KEY)
}

export function getApiUrl(): string {
  const custom = getCustomApiUrl()
  if (custom) return custom
  if (activeWorkingApiUrl) return activeWorkingApiUrl
  if (typeof window !== 'undefined' && !isNativeAndroidApp()) {
    const host = window.location.hostname
    const isLocalHost = host === 'localhost' || host === '127.0.0.1' || host === ''
    if (!isLocalHost && /^[\d.a-z-]+$/i.test(host)) {
      return `${window.location.protocol === 'https:' ? 'https:' : 'http:'}//${host}:8000`
    }
  }
  return DEFAULT_API_URL
}

function getCandidateApiUrls(): string[] {
  const primary = getApiUrl()
  const list = [primary]
  if (isNativeAndroidApp() && !getCustomApiUrl()) {
    if (FALLBACK_API_URL) list.push(FALLBACK_API_URL)
    list.push('http://127.0.0.1:8000', 'http://localhost:8000')
  } else if (FALLBACK_API_URL && !getCustomApiUrl()) {
    list.push(FALLBACK_API_URL)
  }
  return Array.from(new Set(list.filter(Boolean)))
}

async function fetchWithFallback(path: string, init: RequestInit): Promise<{ response: Response; baseUrl: string }> {
  const candidates = getCandidateApiUrls()
  let lastError: unknown = null
  for (const baseUrl of candidates) {
    try {
      const response = await fetch(`${baseUrl}${path}`, init)
      if (!getCustomApiUrl()) activeWorkingApiUrl = baseUrl
      return { response, baseUrl }
    } catch (err) {
      lastError = err
    }
  }
  const reason = lastError instanceof Error ? lastError.message : 'Network request failed'
  throw new Error(`Unable to reach backend (${candidates.join(' or ')}): ${reason}`)
}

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
    refreshPromise = fetch(`${getApiUrl()}/api/auth/refresh`, {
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
  const { response, baseUrl } = await fetchWithFallback(path, { ...options, headers })
  const isAuthEndpoint = path.startsWith('/api/auth/login') || path.startsWith('/api/auth/register') || path.startsWith('/api/auth/refresh') || path.startsWith('/api/auth/password-reset')
  if (response.status === 401 && token && !isAuthEndpoint) {
    const newToken = await tryRefreshToken()
    if (newToken) {
      const retryHeaders = new Headers(options.headers)
      retryHeaders.set('Authorization', `Bearer ${newToken}`)
      if (options.body && !(options.body instanceof FormData) && !retryHeaders.has('Content-Type')) {
        retryHeaders.set('Content-Type', 'application/json')
      }
      const retried = await fetch(`${baseUrl}${path}`, { ...options, headers: retryHeaders })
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

export async function apiAskGemini(question: string, context: string, lang: string, file?: Blob | null): Promise<ApiResponse<{ question: string; answer: string; context: string }>> {
  const form = new FormData()
  form.append('question', question)
  form.append('context', context)
  form.append('lang', lang)
  if (file) form.append('file', file, 'capture.jpg')
  return apiRequest<ApiResponse<{ question: string; answer: string; context: string }>>('/api/vision/ask-gemini', {
    method: 'POST',
    body: form,
  })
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

type AuthConfigResponse = {
  success: boolean
  firebase_api_key: string
  firebase_project_id: string
  firebase_auth_domain: string
  google_enabled: boolean
}

let cachedFirebaseApp: unknown = null

export async function loginWithGoogle() {
  if (isNativeAndroidApp()) {
    throw new Error('Google Sign-In inside the Android app requires native Google Play configuration. Please sign in with email and password here, or use the web browser for Google Sign-In.')
  }

  let apiKey = (import.meta.env.VITE_FIREBASE_API_KEY || '').trim()
  let authDomain = (import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || '').trim()
  let projectId = (import.meta.env.VITE_FIREBASE_PROJECT_ID || '').trim()

  if (!apiKey || !authDomain) {
    const config = await apiRequest<AuthConfigResponse>('/api/auth/config')
    apiKey = apiKey || config.firebase_api_key
    authDomain = authDomain || config.firebase_auth_domain
    projectId = projectId || config.firebase_project_id
  }

  if (!apiKey || !authDomain) {
    throw new Error('Firebase Google Sign-In is not configured on the backend yet.')
  }

  const [{ getApps, initializeApp }, { getAuth, GoogleAuthProvider, signInWithPopup }] = await Promise.all([
    import('firebase/app'),
    import('firebase/auth'),
  ])

  const app = cachedFirebaseApp
    || getApps().find(existing => existing.name === 'smart-vision-google')
    || initializeApp({ apiKey, authDomain, projectId }, 'smart-vision-google')
  cachedFirebaseApp = app

  const auth = getAuth(app as Parameters<typeof getAuth>[0])
  const provider = new GoogleAuthProvider()
  provider.setCustomParameters({ prompt: 'select_account' })

  let firebaseResult
  try {
    firebaseResult = await signInWithPopup(auth, provider)
  } catch (err) {
    const code = (err as { code?: string })?.code || ''
    if (code === 'auth/popup-closed-by-user') throw new Error('Google sign-in popup was closed before completing.')
    if (code === 'auth/popup-blocked') throw new Error('Popup was blocked by the browser. Please allow popups and try again.')
    if (code === 'auth/operation-not-allowed') throw new Error('Enable Google under Firebase Console → Authentication → Sign-in method.')
    if (code === 'auth/unauthorized-domain') throw new Error(`Add "${window.location.hostname}" to Firebase Console → Authentication → Settings → Authorized domains.`)
    throw err
  }

  const idToken = await firebaseResult.user.getIdToken()
  const refreshToken = firebaseResult.user.refreshToken || ''
  const result = await apiRequest<{ success: boolean; uid: string; id_token: string; refresh_token?: string; email?: string; display_name?: string }>(
    '/api/auth/google',
    {
      method: 'POST',
      body: JSON.stringify({
        id_token: idToken,
        refresh_token: refreshToken,
        display_name: firebaseResult.user.displayName || undefined,
        email: firebaseResult.user.email || undefined,
      }),
    },
  )
  setToken(result.id_token)
  if (result.refresh_token) setRefreshToken(result.refresh_token)
  saveIdentity({
    ...result,
    email: result.email || firebaseResult.user.email || undefined,
    display_name: result.display_name || firebaseResult.user.displayName || undefined,
  })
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
