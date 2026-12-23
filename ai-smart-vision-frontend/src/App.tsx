import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowLeft, Bell, Camera, Check, ChevronRight, CircleUserRound, FileText,
  Compass, Copy, Eye, Smile, History, Home, Mic, MicOff,
  Pause, Play, RotateCcw, ScanLine, Search, Settings, ShieldCheck, Sparkles,
  Square, Trash2, Volume2, WalletCards, X,
} from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  BrowserRouter, NavLink, Navigate, Route, Routes, useLocation, useNavigate, useSearchParams,
} from 'react-router-dom'
import {
  apiAskGemini,
  apiRequest,
  apiUpload,
  captureVisibleFrame,
  clearSession,
  getApiUrl,
  getCustomApiUrl,
  getToken,
  getUserId,
  isNativeAndroidApp,
  login,
  loginWithGoogle,
  register,
  resetPassword,
  setCustomApiUrl,
} from './api'
import {
  cleanSpokenPersonName,
  dispatchVoiceAction,
  emitMicLock,
  emitTtsState,
  getSpeechRecognitionCtor,
  isTtsEcho,
  onMicLock,
  onTtsState,
  onVoiceAction,
  parseVoiceCommand,
  type AuthVoiceFields,
  type SpeechRecognitionLike,
} from './voiceAssistant'

type OrbState = 'idle' | 'listening' | 'processing' | 'scanning' | 'speaking' | 'success' | 'error'
type HistoryItem = { id: string; category: string; result: string; date: string; remote?: boolean }
type AppSettings = {
  voice: boolean
  volume: number
  speed: number
  language: string
  contrast: boolean
  motion: boolean
  textSize: 'Standard' | 'Large'
  faceConsent: boolean
  cloudSceneConsent: boolean
  ownerVoiceKeyword?: string
}

const DEFAULT_SETTINGS: AppSettings = {
  voice: true,
  volume: 100,
  speed: 50,
  language: 'en',
  contrast: false,
  motion: false,
  textSize: 'Large',
  faceConsent: false,
  cloudSceneConsent: false,
  ownerVoiceKeyword: '',
}

const LANGUAGE_OPTIONS = [
  { label: 'English', value: 'en', short: 'EN' },
  { label: 'Telugu (తెలుగు)', value: 'te', short: 'TE' },
  { label: 'Hindi (हिन्दी)', value: 'hi', short: 'HI' },
  { label: 'Malayalam (മലയാളം)', value: 'ml', short: 'ML' },
  { label: 'Tamil (தமிழ்)', value: 'ta', short: 'TA' },
  { label: 'Kannada (ಕನ್ನಡ)', value: 'kn', short: 'KN' },
]

function saveLanguagePreference(language: string) {
  const next = { ...loadSettings(), language }
  localStorage.setItem(settingsStorageKey(), JSON.stringify(next))
  if (getToken()) {
    apiRequest('/api/auth/preferences', {
      method: 'PUT',
      body: JSON.stringify({ language }),
    }).catch(() => undefined)
  }
}

function historyStorageKey() {
  return `smartVisionHistory:${getUserId()}`
}

function settingsStorageKey() {
  return `smartVisionSettings:${getUserId()}`
}

function loadSettings(): AppSettings {
  try {
    const parsed = JSON.parse(localStorage.getItem(settingsStorageKey()) || '{}')
    return { ...DEFAULT_SETTINGS, ...parsed }
  } catch {
    return DEFAULT_SETTINGS
  }
}

function applyAccessibilitySettings(settings: AppSettings) {
  document.body.classList.toggle('high-contrast', Boolean(settings.contrast))
  document.body.classList.toggle('reduce-motion', Boolean(settings.motion))
  document.body.classList.toggle('text-large', settings.textSize === 'Large')
}

function initialsFor(name: string) {
  return name.trim().split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0].toUpperCase()).join('') || 'U'
}

function getHistory(): HistoryItem[] {
  try { return JSON.parse(localStorage.getItem(historyStorageKey()) || '[]') } catch { return [] }
}

function saveHistory(category: string, result: string, historyId?: string) {
  const item = { id: historyId || crypto.randomUUID(), category, result, date: new Date().toISOString(), remote: Boolean(historyId) }
  localStorage.setItem(historyStorageKey(), JSON.stringify([item, ...getHistory()].slice(0, 50)))
}

let activeUtterance: SpeechSynthesisUtterance | null = null
let speakTimer = 0
let ttsSafetyTimer = 0
let speechUnlocked = false
let lastTtsEndAt = 0
let lastSpokenAnnouncement: { text: string; fallback?: string } = { text: '' }

type VoiceAssistantSnapshot = {
  enabled: boolean
  listening: boolean
  awake: boolean
  supported: boolean
  needsTap: boolean
  status: string
  lastHeard: string
}

let voiceAssistantSnapshot: VoiceAssistantSnapshot = {
  enabled: true,
  listening: false,
  awake: false,
  supported: true,
  needsTap: false,
  status: 'Say "Hey Vision" to control any screen or sign in',
  lastHeard: '',
}

const VOICE_STATUS_EVENT = 'smartvision:voice-status'
const VOICE_CONTROL_EVENT = 'smartvision:voice-control'
const SETTINGS_UPDATED_EVENT = 'smartvision:settings-updated'
let authVoicePromptField: 'name' | 'email' | 'password' | null = null

function setAuthVoicePromptField(field: 'name' | 'email' | 'password' | null) {
  authVoicePromptField = field
}

function publishVoiceSnapshot(patch: Partial<VoiceAssistantSnapshot>) {
  voiceAssistantSnapshot = { ...voiceAssistantSnapshot, ...patch }
  window.dispatchEvent(new CustomEvent<VoiceAssistantSnapshot>(VOICE_STATUS_EVENT, { detail: voiceAssistantSnapshot }))
}

function sendVoiceControl(action: 'wake' | 'toggle' | 'help' | 'keep-awake') {
  window.dispatchEvent(new CustomEvent<{ action: 'wake' | 'toggle' | 'help' | 'keep-awake' }>(VOICE_CONTROL_EVENT, { detail: { action } }))
}

function resolveUserDisplayName(fallback?: string): string {
  const stored = (localStorage.getItem('smartVisionName') || '').trim()
  if (stored) return stored
  const email = (localStorage.getItem('smartVisionEmail') || '').trim()
  if (email.includes('@')) return email.split('@')[0]
  return (fallback || '').trim() || 'there'
}

function grantFaceConsentSetting() {
  const current = loadSettings()
  if (!current.faceConsent) {
    localStorage.setItem(settingsStorageKey(), JSON.stringify({ ...current, faceConsent: true }))
  }
}

function findVoiceForLanguage(lang: string): SpeechSynthesisVoice | null {
  if (!('speechSynthesis' in window)) return null
  const voices = window.speechSynthesis.getVoices()
  if (!voices.length) return null
  const prefix = lang.toLowerCase().split('-')[0]
  const matches = voices.filter(voice => voice.lang.toLowerCase().startsWith(prefix))
  if (!matches.length) return null
  return (
    matches.find(voice => /google|natural|online|india/i.test(voice.name)) ||
    matches.find(voice => voice.lang.toLowerCase().includes('-in')) ||
    matches[0]
  )
}

function unlockSpeech() {
  if (speechUnlocked || !('speechSynthesis' in window)) return
  speechUnlocked = true
  try {
    window.speechSynthesis.resume()
    const primer = new SpeechSynthesisUtterance(' ')
    primer.volume = 0
    window.speechSynthesis.speak(primer)
  } catch {
    // Ignore unlock failures on browsers without speechSynthesis
  }
}

function speak(text: string, fallbackText?: string, onDone?: () => void) {
  if (!text.trim()) {
    onDone?.()
    return
  }
  lastSpokenAnnouncement = { text, fallback: fallbackText }
  const settings = loadSettings()
  if (!settings.voice || !('speechSynthesis' in window)) {
    onDone?.()
    return
  }
  const lang = settings.language || 'en'
  const matchedVoice = findVoiceForLanguage(lang)
  const spokenText = lang !== 'en' && !matchedVoice && fallbackText ? fallbackText : text
  const spokenLang = lang !== 'en' && !matchedVoice && fallbackText ? 'en-US' : (matchedVoice?.lang || lang)

  window.clearTimeout(speakTimer)
  window.clearTimeout(ttsSafetyTimer)
  emitTtsState(true)
  const finish = () => {
    window.clearTimeout(ttsSafetyTimer)
    lastTtsEndAt = Date.now()
    emitTtsState(false)
    onDone?.()
  }
  const enqueue = () => {
    const utterance = new SpeechSynthesisUtterance(spokenText)
    activeUtterance = utterance
    utterance.volume = Math.max(0.1, Math.min(1, settings.volume / 100))
    utterance.rate = Math.max(0.5, Math.min(2, 0.5 + (settings.speed / 100) * 1.5))
    utterance.lang = spokenLang
    if (matchedVoice) {
      try {
        utterance.voice = matchedVoice
      } catch {
        // Ignore invalid SpeechSynthesisVoice objects on constrained browsers
      }
    }
    emitTtsState(true)
    const maxWaitMs = Math.min(14000, Math.max(2500, spokenText.length * 95))
    ttsSafetyTimer = window.setTimeout(() => {
      if (activeUtterance === utterance) {
        activeUtterance = null
        finish()
      }
    }, maxWaitMs)
    utterance.onend = () => {
      if (activeUtterance === utterance) {
        activeUtterance = null
        finish()
      }
    }
    utterance.onerror = () => {
      if (activeUtterance === utterance) {
        activeUtterance = null
        finish()
      }
    }
    try {
      window.speechSynthesis.resume()
      window.speechSynthesis.speak(utterance)
    } catch {
      if (activeUtterance === utterance) {
        activeUtterance = null
        finish()
      }
    }
  }

  if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
    window.speechSynthesis.cancel()
    speakTimer = window.setTimeout(enqueue, 60)
  } else {
    enqueue()
  }
}

function repeatLastAnnouncement() {
  if (lastSpokenAnnouncement.text) {
    speak(lastSpokenAnnouncement.text, lastSpokenAnnouncement.fallback)
  } else {
    speak('Nothing has been spoken yet. Say Hey Vision followed by object, currency, text, face, or navigation.')
  }
}

function apiErrorMessage(response: { voice_response?: string; error?: { message?: string } | null }, fallback: string) {
  const messages = [response.voice_response, response.error?.message]
    .filter((message): message is string => Boolean(message))
  return messages.join(' — ') || fallback
}

function VisionOrb({ state = 'idle', small = false }: { state?: OrbState; small?: boolean }) {
  return (
    <div className={`orb-wrap ${small ? 'orb-small' : ''}`} aria-label={`AI vision orb: ${state}`}>
      <div className={`orb orb-${state}`}>
        <div className="orb-core"><Eye size={small ? 22 : 34} /></div>
        <div className="orbit orbit-a" /><div className="orbit orbit-b" /><div className="orbit orbit-c" />
        {state === 'speaking' && <div className="sound-bars"><i /><i /><i /><i /><i /></div>}
      </div>
    </div>
  )
}

function GlassCard({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`glass-card ${className}`}>{children}</div>
}

function Header({ title, back = false }: { title?: string; back?: boolean }) {
  const navigate = useNavigate()
  const [showStatus, setShowStatus] = useState(false)
  const [models, setModels] = useState<Record<string, { loaded?: boolean; configured?: boolean }> | null>(null)
  const [statusError, setStatusError] = useState('')
  const [lang, setLang] = useState(() => loadSettings().language || 'en')
  const openStatus = async () => {
    setShowStatus(true)
    setStatusError('')
    try {
      const res = await apiRequest<{ success: boolean; models: Record<string, { loaded?: boolean; configured?: boolean }> }>('/api/models/status')
      setModels(res.models)
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : 'Unable to check system status.')
    }
  }
  return (
    <>
      <header className="top-header">
        {back ? (
          <button className="icon-button" onClick={() => navigate(-1)} aria-label="Go back"><ArrowLeft /></button>
        ) : (
          <div className="brand-mark"><Eye /></div>
        )}
        {title ? <strong className="header-title">{title}</strong> : (
          <div className="brand-copy"><strong>AI SMART VISION</strong><span>SEE BEYOND LIMITS</span></div>
        )}
        <div className="header-actions">
          <select
            className="lang-pill"
            aria-label="Preferred recognition language"
            value={lang}
            onChange={e => {
              const nextLang = e.target.value
              setLang(nextLang)
              saveLanguagePreference(nextLang)
            }}
          >
            {LANGUAGE_OPTIONS.map(opt => <option key={opt.value} value={opt.value}>{opt.short}</option>)}
          </select>
          <button className="icon-button" onClick={() => { void openStatus() }} aria-label="System status"><Bell /></button>
          <button className="icon-button" onClick={() => navigate('/profile')} aria-label="Open profile"><CircleUserRound /></button>
        </div>
      </header>
      {showStatus && (
        <div className="modal-backdrop" onClick={() => setShowStatus(false)} onKeyDown={e => e.key === 'Escape' && setShowStatus(false)}>
          <div className="confirm-dialog status-dialog" role="dialog" aria-modal="true" aria-label="System and model status" onClick={e => e.stopPropagation()}>
            <strong>System & Model Status</strong>
            {statusError && <p>{statusError}</p>}
            {models && (
              <div className="status-list">
                <div><span>Object Detection</span><b>{models.object_detection?.loaded ? 'Ready' : 'Unavailable'}</b></div>
                <div><span>Text Reading (OCR)</span><b>{models.ocr?.loaded ? 'Ready' : 'Unavailable'}</b></div>
                <div><span>Currency Detection</span><b>{models.currency_detection?.loaded ? 'Ready' : 'Unavailable'}</b></div>
                <div><span>Face Recognition</span><b>{models.face_recognition?.loaded ? 'Ready' : 'Unavailable'}</b></div>
                <div><span>Scene Understanding</span><b>{models.gemini?.configured ? 'Configured' : 'Not configured'}</b></div>
              </div>
            )}
            <button className="primary full-dialog-btn" onClick={() => setShowStatus(false)}>Close</button>
          </div>
        </div>
      )}
    </>
  )
}

function BottomNav() {
  return (
    <nav className="bottom-nav" aria-label="Primary navigation">
      <NavLink to="/home"><Home /><span>Home</span></NavLink>
      <NavLink to="/scan"><ScanLine /><span>Scan</span></NavLink>
      <NavLink to="/history"><History /><span>History</span></NavLink>
      <NavLink to="/profile"><CircleUserRound /><span>Profile</span></NavLink>
    </nav>
  )
}

function HeyVisionBanner() {
  const [snap, setSnap] = useState<VoiceAssistantSnapshot>(voiceAssistantSnapshot)
  useEffect(() => {
    const handler = (event: Event) => {
      const custom = event as CustomEvent<VoiceAssistantSnapshot>
      if (custom.detail) setSnap(custom.detail)
    }
    window.addEventListener(VOICE_STATUS_EVENT, handler)
    return () => window.removeEventListener(VOICE_STATUS_EVENT, handler)
  }, [])
  return (
    <div className={`hey-vision-bar ${snap.awake ? 'awake' : ''} ${snap.listening ? 'listening' : ''}`} role="region" aria-label="Hey Vision voice assistant">
      <button
        type="button"
        className="hey-vision-trigger"
        onClick={() => {
          unlockSpeech()
          sendVoiceControl('wake')
        }}
        aria-label="Speak voice command to Hey Vision"
      >
        <span className="hey-vision-mic">{snap.listening ? <Mic size={19} /> : <MicOff size={19} />}</span>
        <span className="hey-vision-copy">
          <strong>{snap.awake ? 'Listening for command…' : snap.listening ? 'Hey Vision Ready' : 'Tap to Start "Hey Vision"'}</strong>
          <small>{snap.lastHeard ? `Heard: "${snap.lastHeard}"` : snap.status}</small>
        </span>
      </button>
      {snap.supported && (
        <button
          type="button"
          className="hey-vision-mute"
          onClick={() => sendVoiceControl('toggle')}
          aria-pressed={snap.enabled}
          aria-label={snap.enabled ? 'Pause Hey Vision listening' : 'Resume Hey Vision listening'}
        >
          {snap.enabled ? 'On' : 'Paused'}
        </button>
      )}
    </div>
  )
}

function GlobalVoiceAssistant({ hasToken }: { hasToken: boolean }) {
  const navigate = useNavigate()
  const location = useLocation()
  const pathnameRef = useRef(location.pathname)
  const hasTokenRef = useRef(hasToken)
  useEffect(() => {
    pathnameRef.current = location.pathname
  }, [location.pathname])
  useEffect(() => {
    hasTokenRef.current = hasToken
    if (!hasToken) {
      sessionStorage.removeItem('smartVisionWelcomed')
    }
  }, [hasToken])

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const enabledRef = useRef(true)
  const awakeRef = useRef(false)
  const ttsSpeakingRef = useRef(false)
  const micLockedRef = useRef(false)
  const mountedRef = useRef(true)
  const restartTimerRef = useRef(0)
  const awakeTimerRef = useRef(0)

  const stopRecognizer = () => {
    window.clearTimeout(restartTimerRef.current)
    const rec = recognitionRef.current
    recognitionRef.current = null
    if (rec) {
      rec.onresult = null
      rec.onerror = null
      rec.onend = null
      try {
        rec.abort?.()
        rec.stop()
      } catch {
        // Ignore stop errors when already inactive
      }
    }
    publishVoiceSnapshot({ listening: false })
  }

  const openAwakeWindow = (ms = 14000) => {
    awakeRef.current = true
    publishVoiceSnapshot({ awake: true })
    window.clearTimeout(awakeTimerRef.current)
    awakeTimerRef.current = window.setTimeout(() => {
      awakeRef.current = false
      publishVoiceSnapshot({ awake: false })
    }, ms)
  }

  const executeIntent = async (transcript: string) => {
    if (Date.now() - lastTtsEndAt < 300 || isTtsEcho(transcript, lastSpokenAnnouncement.text)) {
      return
    }
    const ownerKeyword = (loadSettings().ownerVoiceKeyword || '').trim()
    const intent = parseVoiceCommand(transcript, awakeRef.current, ownerKeyword, {
      pathname: pathnameRef.current,
      hasToken: hasTokenRef.current,
      authPromptField: authVoicePromptField,
    })
    if (intent.type === 'ignore') return

    publishVoiceSnapshot({ lastHeard: transcript })
    window.clearTimeout(awakeTimerRef.current)
    awakeRef.current = false
    publishVoiceSnapshot({ awake: false })

    if (intent.type === 'wake') {
      openAwakeWindow(15000)
      const prompt = hasTokenRef.current
        ? 'I am listening. Say go to object, currency, text, face, navigation, enroll name, or ask Gemini.'
        : 'I am listening. Say create account with your name, email, and password, or say sign in.'
      publishVoiceSnapshot({ status: prompt })
      speak(prompt)
      return
    }

    if (intent.type === 'auth') {
      if (intent.mode === 'logout') {
        if (!hasTokenRef.current) {
          speak('You are not signed in yet.')
          return
        }
        try {
          await apiRequest('/api/auth/logout', { method: 'POST' })
        } catch {
          // Ignore server logout failure; clear local session
        } finally {
          clearSession()
          sessionStorage.removeItem('smartVisionWelcomed')
          publishVoiceSnapshot({ status: 'Signed out' })
          speak('You have been signed out. Say sign in or create account anytime.')
          navigate('/login', { replace: true })
        }
        return
      }

      if (intent.mode === 'get-started') {
        const dest = hasTokenRef.current ? '/home' : '/login'
        navigate(dest)
        if (!hasTokenRef.current) {
          speak('Sign in screen. Say your email and password, or say create account.')
        }
        return
      }

      if (intent.mode === 'register') {
        if (hasTokenRef.current) {
          clearSession()
          sessionStorage.removeItem('smartVisionWelcomed')
        }
        const pendingPayload = { ...(intent.fields || {}), guided: true }
        publishVoiceSnapshot({ status: intent.spoken })
        if (pathnameRef.current === '/register') {
          dispatchVoiceAction({ action: 'auth-fill', fields: pendingPayload })
        } else {
          sessionStorage.setItem('smartVisionPendingAuth', JSON.stringify(pendingPayload))
          navigate('/register')
        }
        return
      }

      if (intent.mode === 'login') {
        if (hasTokenRef.current && !intent.fields?.email && !intent.fields?.password) {
          speak(`You are already signed in as ${resolveUserDisplayName()}. Say go to home, object, currency, face, or navigation.`)
          return
        }
        const pendingPayload = { ...(intent.fields || {}), guided: true }
        publishVoiceSnapshot({ status: intent.spoken })
        if (pathnameRef.current === '/login') {
          dispatchVoiceAction({ action: 'auth-fill', fields: pendingPayload })
        } else {
          sessionStorage.setItem('smartVisionPendingAuth', JSON.stringify(pendingPayload))
          navigate('/login')
        }
        return
      }

      if (intent.mode === 'forgot-password') {
        publishVoiceSnapshot({ status: intent.spoken })
        if (pathnameRef.current === '/login') {
          dispatchVoiceAction({ action: 'auth-forgot', fields: intent.fields })
        } else {
          sessionStorage.setItem('smartVisionPendingAuth', JSON.stringify({ ...(intent.fields || {}), forgot: true }))
          navigate('/login')
        }
        return
      }

      if (intent.mode === 'submit') {
        if (pathnameRef.current === '/login' || pathnameRef.current === '/register') {
          dispatchVoiceAction({ action: 'auth-submit' })
        }
        return
      }

      // 'fill' mode
      if (pathnameRef.current === '/profile' && intent.fields?.name) {
        dispatchVoiceAction({ action: 'profile-name', name: intent.fields.name })
        return
      }
      if (pathnameRef.current === '/' && !hasTokenRef.current) {
        const target = intent.fields?.name ? '/register' : '/login'
        sessionStorage.setItem('smartVisionPendingAuth', JSON.stringify({ ...(intent.fields || {}), guided: true }))
        navigate(target)
        return
      }
      if (pathnameRef.current === '/login' || pathnameRef.current === '/register') {
        dispatchVoiceAction({ action: 'auth-fill', fields: { ...(intent.fields || {}), guided: true } })
      } else {
        speak('Please open login or create account to dictate account details.')
      }
      return
    }

    if (intent.type === 'language') {
      saveLanguagePreference(intent.lang)
      window.dispatchEvent(new Event(SETTINGS_UPDATED_EVENT))
      const msg = `Language changed to ${intent.label}.`
      publishVoiceSnapshot({ status: msg })
      speak(msg)
      return
    }

    if (intent.type === 'setting') {
      const current = loadSettings()
      const next: AppSettings = { ...current }
      if (intent.key === 'contrast' && intent.value !== undefined) next.contrast = intent.value
      if (intent.key === 'motion' && intent.value !== undefined) next.motion = intent.value
      if (intent.key === 'faceConsent' && intent.value !== undefined) next.faceConsent = intent.value
      if (intent.key === 'textSize' && intent.textSize) next.textSize = intent.textSize
      if (intent.key === 'speed' && intent.speedDelta) {
        next.speed = Math.max(0, Math.min(100, (current.speed ?? 50) + intent.speedDelta))
      }
      if (intent.key === 'ownerKeyword') next.ownerVoiceKeyword = intent.keyword || ''
      localStorage.setItem(settingsStorageKey(), JSON.stringify(next))
      applyAccessibilitySettings(next)
      window.dispatchEvent(new Event(SETTINGS_UPDATED_EVENT))
      if (hasTokenRef.current && intent.key === 'speed') {
        const rate = Math.max(0.5, Math.min(2, Number((0.5 + (next.speed / 100) * 1.5).toFixed(2))))
        apiRequest('/api/auth/preferences', {
          method: 'PUT',
          body: JSON.stringify({ language: next.language, voice_enabled: next.voice, speech_rate: rate }),
        }).catch(() => undefined)
      }
      publishVoiceSnapshot({ status: intent.spoken })
      speak(intent.spoken)
      return
    }

    if (intent.type === 'onboarding') {
      if (intent.action === 'skip') dispatchVoiceAction({ action: 'onboarding-skip' })
      else dispatchVoiceAction({ action: 'onboarding-next' })
      return
    }

    if (intent.type === 'navigate-back') {
      if (pathnameRef.current === '/') {
        speak('Already on the welcome screen.')
      } else {
        speak('Going back.')
        navigate(-1)
      }
      return
    }

    // Require login for protected recognition / dashboard routes
    if (!hasTokenRef.current && (intent.type === 'route' || intent.type === 'enroll-face' || intent.type === 'enroll-face-prompt' || intent.type === 'history')) {
      const prompt = 'Please sign in or create an account first. Say sign in with your email and password, or say create account.'
      publishVoiceSnapshot({ status: prompt })
      speak(prompt)
      if (pathnameRef.current !== '/login' && pathnameRef.current !== '/register') {
        navigate('/login')
      }
      return
    }

    if (intent.type === 'history') {
      publishVoiceSnapshot({ status: intent.spoken })
      if (pathnameRef.current !== '/history') {
        speak(intent.spoken)
        navigate('/history?autostart=1')
        return
      }
      if (intent.action === 'clear') dispatchVoiceAction({ action: 'history-clear' })
      else if (intent.action === 'filter') dispatchVoiceAction({ action: 'history-filter', filter: intent.filter })
      else dispatchVoiceAction({ action: 'history-read' })
      return
    }

    if (intent.type === 'gemini-ask') {
      if (!hasTokenRef.current) {
        const msg = 'Please sign in first to ask Gemini.'
        publishVoiceSnapshot({ status: msg })
        speak(msg)
        return
      }
      publishVoiceSnapshot({ status: `Searching Gemini: "${intent.query}"` })
      const inRecognitionScreen = pathnameRef.current.startsWith('/scan') || pathnameRef.current === '/navigation' || pathnameRef.current === '/assistant'
      if (inRecognitionScreen && hasTokenRef.current) {
        dispatchVoiceAction({ action: 'gemini-ask', query: intent.query })
      } else {
        try {
          const lang = loadSettings().language || 'en'
          const res = await apiAskGemini(intent.query, 'general', lang, null)
          const ans = res.voice_response || res.data?.answer || 'No answer returned from Gemini.'
          publishVoiceSnapshot({ status: ans })
          speak(ans, res.speech_fallback)
        } catch (err) {
          const msg = err instanceof Error ? err.message : 'Unable to ask Gemini right now.'
          publishVoiceSnapshot({ status: msg })
          speak(msg)
        }
      }
      return
    }

    if (intent.type === 'enroll-face') {
      grantFaceConsentSetting()
      publishVoiceSnapshot({ status: `Enrolling ${intent.name} by voice` })
      if (pathnameRef.current === '/scan/faces') {
        speak(`Enrolling ${intent.name}. Look at the camera.`)
        dispatchVoiceAction({ action: 'voice-enroll', name: intent.name })
      } else {
        speak(`Opening face recognition to enroll ${intent.name}.`)
        navigate(`/scan/faces?autostart=1&enrollName=${encodeURIComponent(intent.name)}`)
      }
      return
    }

    if (intent.type === 'enroll-face-prompt') {
      grantFaceConsentSetting()
      publishVoiceSnapshot({ status: 'Opening voice face enrollment' })
      if (pathnameRef.current === '/scan/faces') {
        dispatchVoiceAction({ action: 'voice-enroll' })
      } else {
        navigate('/scan/faces?autostart=1&voiceEnroll=1')
      }
      return
    }

    if (intent.type === 'route') {
      if (intent.enableFaceConsent) grantFaceConsentSetting()
      publishVoiceSnapshot({ status: intent.spoken })
      speak(intent.spoken)
      navigate(intent.path)
      return
    }

    if (intent.type === 'page-action') {
      if (intent.action === 'mute') {
        window.speechSynthesis?.cancel()
        emitTtsState(false)
        publishVoiceSnapshot({ status: 'Voice output stopped' })
        return
      }
      if (intent.action === 'repeat') {
        repeatLastAnnouncement()
        return
      }
      if (intent.action === 'scan' && !pathnameRef.current.startsWith('/scan') && pathnameRef.current !== '/navigation' && pathnameRef.current !== '/assistant') {
        if (!hasTokenRef.current) {
          speak('Please sign in first to scan.')
          navigate('/login')
          return
        }
        speak('Opening object recognition and starting camera scan.')
        navigate('/scan/objects?autostart=1')
        return
      }
      dispatchVoiceAction({ action: intent.action })
      return
    }

    if (intent.type === 'help') {
      const helpMsg = hasTokenRef.current
        ? 'You can say Hey Vision open object, currency, text, face, or navigation; scan now or stop; enroll followed by a name; ask Gemini anything; change language; read history; settings; or sign out.'
        : 'Welcome to AI Smart Vision. Say Hey Vision create account with your name, email, and password to register, or say Hey Vision sign in with your email and password.'
      publishVoiceSnapshot({ status: helpMsg })
      speak(helpMsg)
    }
  }

  const startRecognizer = () => {
    if (!mountedRef.current || !enabledRef.current || ttsSpeakingRef.current || micLockedRef.current) return
    if (recognitionRef.current) return
    const SpeechRec = getSpeechRecognitionCtor()
    if (!SpeechRec) {
      publishVoiceSnapshot({ supported: false, listening: false, status: 'Voice commands are unavailable in this browser' })
      return
    }
    try {
      const recognition = new SpeechRec()
      recognitionRef.current = recognition
      recognition.lang = 'en-IN'
      recognition.continuous = true
      recognition.interimResults = false
      recognition.maxAlternatives = 1
      recognition.onresult = event => {
        const startIndex = event.resultIndex ?? Math.max(0, event.results.length - 1)
        for (let i = startIndex; i < event.results.length; i += 1) {
          const item = event.results[i]
          if (item && item.isFinal === false) continue
          const conf = item?.[0]?.confidence
          if (typeof conf === 'number' && conf > 0 && conf < 0.45) continue
          const transcript = item?.[0]?.transcript?.trim()
          if (transcript) void executeIntent(transcript)
        }
      }
      recognition.onerror = err => {
        const code = err?.error || ''
        if (code === 'not-allowed' || code === 'service-not-allowed') {
          enabledRef.current = false
          stopRecognizer()
          publishVoiceSnapshot({ enabled: false, needsTap: true, status: 'Microphone permission needed — tap here to enable voice' })
          return
        }
        if (code === 'no-speech' || code === 'aborted') return
        stopRecognizer()
        restartTimerRef.current = window.setTimeout(startRecognizer, 900)
      }
      recognition.onend = () => {
        recognitionRef.current = null
        publishVoiceSnapshot({ listening: false })
        if (mountedRef.current && enabledRef.current && !ttsSpeakingRef.current && !micLockedRef.current) {
          restartTimerRef.current = window.setTimeout(startRecognizer, 350)
        }
      }
      recognition.start()
      publishVoiceSnapshot({
        supported: true,
        listening: true,
        needsTap: false,
        status: hasTokenRef.current
          ? 'Listening — say "Hey Vision open object, currency, face, or navigation"'
          : 'Listening — say "Hey Vision create account" or "Hey Vision sign in"',
      })
    } catch {
      recognitionRef.current = null
      publishVoiceSnapshot({ listening: false, needsTap: true, status: 'Tap here to start "Hey Vision" voice listening' })
    }
  }

  useEffect(() => {
    mountedRef.current = true

    const unsubTts = onTtsState(speaking => {
      ttsSpeakingRef.current = speaking
      if (speaking) {
        stopRecognizer()
      } else if (enabledRef.current && !micLockedRef.current) {
        window.clearTimeout(restartTimerRef.current)
        restartTimerRef.current = window.setTimeout(startRecognizer, 650)
      }
    })

    const unsubMic = onMicLock(locked => {
      micLockedRef.current = locked
      if (locked) {
        stopRecognizer()
      } else if (enabledRef.current && !ttsSpeakingRef.current) {
        window.clearTimeout(restartTimerRef.current)
        restartTimerRef.current = window.setTimeout(startRecognizer, 550)
      }
    })

    const handleControl = (event: Event) => {
      const action = (event as CustomEvent<{ action: 'wake' | 'toggle' | 'help' | 'keep-awake' }>).detail?.action
      if (action === 'toggle') {
        enabledRef.current = !enabledRef.current
        publishVoiceSnapshot({ enabled: enabledRef.current })
        if (enabledRef.current) {
          unlockSpeech()
          startRecognizer()
          speak('Hey Vision voice assistant enabled.')
        } else {
          stopRecognizer()
          publishVoiceSnapshot({ awake: false, status: 'Voice commands paused — tap On to resume' })
        }
      } else if (action === 'wake') {
        unlockSpeech()
        enabledRef.current = true
        publishVoiceSnapshot({ enabled: true })
        stopRecognizer()
        openAwakeWindow(15000)
        startRecognizer()
        speak(
          hasTokenRef.current
            ? 'Listening. Say object, currency, text, face, navigation, or ask Gemini.'
            : 'Listening. Say create account or sign in with your details.',
        )
      } else if (action === 'keep-awake') {
        enabledRef.current = true
        publishVoiceSnapshot({ enabled: true })
        openAwakeWindow(20000)
        if (!recognitionRef.current && !ttsSpeakingRef.current && !micLockedRef.current) {
          const delay = Math.max(0, 650 - (Date.now() - lastTtsEndAt))
          window.clearTimeout(restartTimerRef.current)
          restartTimerRef.current = window.setTimeout(startRecognizer, delay)
        }
      }
    }
    window.addEventListener(VOICE_CONTROL_EVENT, handleControl)

    const onFirstGesture = () => {
      unlockSpeech()
      if (hasTokenRef.current && !sessionStorage.getItem('smartVisionWelcomed')) {
        sessionStorage.setItem('smartVisionWelcomed', '1')
        openAwakeWindow(9000)
        const msg = `Hi ${resolveUserDisplayName()}, welcome! What can I do for you?`
        publishVoiceSnapshot({ status: msg })
        speak(msg)
      }
      if (enabledRef.current && !recognitionRef.current && !ttsSpeakingRef.current && !micLockedRef.current) {
        startRecognizer()
      }
    }
    window.addEventListener('pointerdown', onFirstGesture, { once: true })
    window.addEventListener('keydown', onFirstGesture, { once: true })

    startRecognizer()

    return () => {
      mountedRef.current = false
      window.removeEventListener(VOICE_CONTROL_EVENT, handleControl)
      window.removeEventListener('pointerdown', onFirstGesture)
      window.removeEventListener('keydown', onFirstGesture)
      window.clearTimeout(awakeTimerRef.current)
      unsubTts()
      unsubMic()
      stopRecognizer()
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Greet newly logged-in / registered user across route changes
  useEffect(() => {
    if (!hasToken) return
    if (!sessionStorage.getItem('smartVisionPendingGreeting')) return
    const timer = window.setTimeout(() => {
      const pendingName = sessionStorage.getItem('smartVisionPendingGreeting')
      if (!pendingName) return
      sessionStorage.removeItem('smartVisionPendingGreeting')
      sessionStorage.setItem('smartVisionWelcomed', '1')
      openAwakeWindow(10000)
      const msg = `Hi ${pendingName}, welcome! What can I do for you?`
      publishVoiceSnapshot({ status: msg })
      speak(msg)
    }, 180)
    return () => window.clearTimeout(timer)
  }, [hasToken, location.pathname])

  return null
}

function AppLayout({ children, title, back }: { children: ReactNode; title?: string; back?: boolean }) {
  return (
    <div className="app-shell">
      <Header title={title} back={back} />
      <main className="page-content">
        <HeyVisionBanner />
        {children}
      </main>
      <BottomNav />
    </div>
  )
}

function Splash() {
  const navigate = useNavigate()
  return (
    <div className="splash">
      <div className="ambient ambient-one" /><div className="ambient ambient-two" />
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="splash-content">
        <VisionOrb small />
        <div className="brand-lockup"><Eye size={25} /><span>AI SMART VISION</span></div>
        <h1>SEE BEYOND<br /><em>LIMITS.</em></h1>
        <p>{getToken() ? 'Say "Hey Vision" or tap Get Started for hands-free vision guidance.' : 'Your intelligent vision companion. Say "Hey Vision create account" or "Hey Vision sign in".'}</p>
        <HeyVisionBanner />
        <button className="primary-button" onClick={() => { unlockSpeech(); navigate(getToken() ? '/home' : '/login') }}>Get Started <ChevronRight /></button>
      </motion.div>
    </div>
  )
}

function Onboarding() {
  const navigate = useNavigate()
  const [slide, setSlide] = useState(0)
  const slides = [
    { title: 'See Your Surroundings', copy: 'Understand the world around you using intelligent object detection.', icon: Eye },
    { title: 'Read Everything', copy: 'Read books, labels, documents, and signboards with visual text recognition.', icon: FileText },
    { title: 'Hear Your World', copy: 'Experience intelligent voice guidance and real-time assistance.', icon: Volume2 },
  ]
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'onboarding-skip') {
      speak('Opening Smart Vision home.')
      navigate('/home')
    } else if (detail.action === 'onboarding-next' || detail.action === 'scan') {
      if (slide < 2) {
        const nextSlide = slide + 1
        setSlide(nextSlide)
        speak(`${slides[nextSlide].title}. ${slides[nextSlide].copy}`)
      } else {
        speak('Opening Smart Vision home.')
        navigate('/home')
      }
    }
  }))
  const Icon = slides[slide].icon
  return (
    <div className="onboarding">
      <button className="text-button skip" onClick={() => navigate('/home')}>Skip</button>
      <HeyVisionBanner />
      <motion.div key={slide} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} className="onboarding-visual">
        <div className="illustration"><Icon /><div className="illustration-ring" /></div>
        <h1>{slides[slide].title}</h1>
        <p>{slides[slide].copy}</p>
      </motion.div>
      <div className="progress-dots">{slides.map((_, i) => <i key={i} className={i === slide ? 'active' : ''} />)}</div>
      <button className="primary-button" onClick={() => slide < 2 ? setSlide(slide + 1) : navigate('/home')}>
        {slide < 2 ? 'Next' : 'Get Started'} <ChevronRight />
      </button>
    </div>
  )
}

function AuthPage({ registerMode = false }: { registerMode?: boolean }) {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [showServer, setShowServer] = useState(false)
  const [serverUrl, setServerUrl] = useState(() => getCustomApiUrl() || getApiUrl())

  const nameRef = useRef(name)
  const emailRef = useRef(email)
  const passwordRef = useRef(password)
  const registerModeRef = useRef(registerMode)
  useEffect(() => {
    nameRef.current = name
    emailRef.current = email
    passwordRef.current = password
    registerModeRef.current = registerMode
  }, [name, email, password, registerMode])

  const promptNextField = (curName: string, curEmail: string, curPass: string, isReg: boolean) => {
    const promptWithAwake = (msg: string, field: 'name' | 'email' | 'password') => {
      setAuthVoicePromptField(field)
      setNotice(msg)
      speak(msg, undefined, () => {
        sendVoiceControl('keep-awake')
      })
    }
    if (isReg && !curName.trim()) {
      promptWithAwake('Please say your display name.', 'name')
      return false
    }
    if (!curEmail.trim() || !curEmail.includes('@')) {
      promptWithAwake(
        isReg
          ? (curName.trim() ? `Display name set to ${curName}. Now say your email address.` : 'Please say your email address.')
          : 'Please say your email address, or say use saved email.',
        'email',
      )
      return false
    }
    if (curPass.length < 8) {
      promptWithAwake(
        curPass.length > 0
          ? 'Password must be at least 8 characters. Please say a longer password.'
          : `Email set to ${curEmail}. Now say your password, at least 8 characters.`,
        'password',
      )
      return false
    }
    setAuthVoicePromptField(null)
    return true
  }

  const submitWithValues = async (curName = nameRef.current, curEmail = emailRef.current, curPass = passwordRef.current, fromVoice = false) => {
    const isReg = registerModeRef.current
    if (isReg && curName.trim().length === 0) {
      const msg = 'Please enter a display name.'
      setError(msg)
      if (fromVoice) promptNextField(curName, curEmail, curPass, isReg)
      return
    }
    if (!curEmail.trim() || !curEmail.includes('@')) {
      const msg = 'Please enter a valid email address.'
      setError(msg)
      if (fromVoice) promptNextField(curName, curEmail, curPass, isReg)
      return
    }
    if (curPass.length < 8) {
      const msg = 'Password must be at least 8 characters.'
      setError(msg)
      if (fromVoice) promptNextField(curName, curEmail, curPass, isReg)
      return
    }
    setAuthVoicePromptField(null)
    setBusy(true)
    setError('')
    setNotice('')
    unlockSpeech()
    try {
      if (isReg) {
        await register(curEmail, curPass, curName)
        localStorage.setItem('smartVisionLastEmail', curEmail.trim())
        sessionStorage.setItem('smartVisionPendingGreeting', resolveUserDisplayName(curName))
        navigate('/onboarding')
      } else {
        await login(curEmail, curPass)
        localStorage.setItem('smartVisionLastEmail', curEmail.trim())
        sessionStorage.setItem('smartVisionPendingGreeting', resolveUserDisplayName(curEmail.split('@')[0]))
        navigate('/home')
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Authentication failed.'
      setError(msg)
      if (fromVoice || loadSettings().voice) speak(msg)
      if (/reach backend|failed to fetch/i.test(msg)) setShowServer(true)
    } finally {
      setBusy(false)
    }
  }

  const submit = () => submitWithValues(nameRef.current, emailRef.current, passwordRef.current, false)

  const handleGoogleSignIn = async () => {
    setAuthVoicePromptField(null)
    setBusy(true)
    setError('')
    setNotice('')
    unlockSpeech()
    try {
      const res = await loginWithGoogle()
      if (res.email) localStorage.setItem('smartVisionLastEmail', res.email.trim())
      sessionStorage.setItem('smartVisionPendingGreeting', resolveUserDisplayName(res.display_name || res.email?.split('@')[0]))
      navigate('/home')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Google sign-in failed.'
      setError(msg)
      if (loadSettings().voice) speak(msg)
      if (/reach backend|failed to fetch/i.test(msg)) setShowServer(true)
    } finally {
      setBusy(false)
    }
  }

  const saveAuthServer = async () => {
    setError('')
    setNotice('')
    setCustomApiUrl(serverUrl)
    try {
      const res = await apiRequest<{ status: string }>('/api/health')
      setNotice(res.status === 'healthy' ? `Connected to ${getApiUrl()}` : `Reached ${getApiUrl()}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cannot reach backend server.')
    }
  }

  const handleReset = async (targetEmail = emailRef.current) => {
    if (!targetEmail.trim() || !targetEmail.includes('@')) {
      const msg = 'Enter or say your email address first to receive a password reset link.'
      setError(msg)
      speak(msg)
      return
    }
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const res = await resetPassword(targetEmail.trim())
      const msg = res.message || 'Password reset email sent if the account exists.'
      setNotice(msg)
      speak(msg)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Password reset request failed.'
      setError(msg)
      speak(msg)
    } finally {
      setBusy(false)
    }
  }

  const applyVoiceAuthFields = (fields: AuthVoiceFields & { guided?: boolean; forgot?: boolean }) => {
    if (fields.clear) {
      setName('')
      setEmail('')
      setPassword('')
      setError('')
      setNotice('Form cleared.')
      if (fields.guided) promptNextField('', '', '', registerModeRef.current)
      return
    }
    let nextName = nameRef.current
    let nextEmail = emailRef.current
    let nextPass = passwordRef.current
    if (fields.name !== undefined && fields.name.trim()) {
      nextName = fields.name.trim()
      nameRef.current = nextName
      setName(nextName)
    }
    if (fields.useSavedEmail) {
      const saved = (localStorage.getItem('smartVisionLastEmail') || localStorage.getItem('smartVisionEmail') || '').trim()
      if (saved) {
        nextEmail = saved
        emailRef.current = saved
        setEmail(saved)
      }
    }
    if (fields.email !== undefined && fields.email.trim()) {
      nextEmail = fields.email.trim()
      emailRef.current = nextEmail
      setEmail(nextEmail)
    }
    if (fields.password !== undefined && fields.password.trim()) {
      nextPass = fields.password.trim()
      passwordRef.current = nextPass
      setPassword(nextPass)
    }
    if (fields.forgot) {
      void handleReset(nextEmail)
      return
    }
    const ready = promptNextField(nextName, nextEmail, nextPass, registerModeRef.current)
    if (ready || fields.submit) {
      void submitWithValues(nextName, nextEmail, nextPass, true)
    }
  }

  useEffect(() => {
    setAuthVoicePromptField(null)
    if (!sessionStorage.getItem('smartVisionPendingAuth')) {
      return () => {
        setAuthVoicePromptField(null)
      }
    }
    const timer = window.setTimeout(() => {
      const rawPending = sessionStorage.getItem('smartVisionPendingAuth')
      if (!rawPending) return
      sessionStorage.removeItem('smartVisionPendingAuth')
      try {
        const parsed = JSON.parse(rawPending) as AuthVoiceFields
        applyVoiceAuthFields(parsed)
      } catch {
        // Ignore malformed pending auth payload
      }
    }, 80)
    return () => {
      window.clearTimeout(timer)
      setAuthVoicePromptField(null)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [registerMode])

  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'auth-fill' && detail.fields) {
      applyVoiceAuthFields({ ...detail.fields, guided: true })
    } else if (detail.action === 'auth-submit') {
      void submitWithValues(nameRef.current, emailRef.current, passwordRef.current, true)
    } else if (detail.action === 'auth-forgot') {
      void handleReset(detail.fields?.email || emailRef.current)
    }
  }))

  return (
    <div className="onboarding auth-page">
      <button className="text-button skip" onClick={() => navigate('/')}>Back</button>
      <HeyVisionBanner />
      <div className="onboarding-visual">
        <VisionOrb small />
        <h1>{registerMode ? 'Create Account' : 'Welcome Back'}</h1>
        <p>{registerMode ? 'Create your Smart Vision profile — type or say your name, email, and password.' : 'Sign in to connect to your vision assistant — type or speak your email and password.'}</p>
      </div>
      <form className="auth-form" onSubmit={e => { e.preventDefault(); void submit() }}>
        {registerMode && <input value={name} onChange={e => setName(e.target.value)} placeholder="Display name" aria-label="Display name" required />}
        <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email" aria-label="Email" required />
        <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password (minimum 8 characters)" aria-label="Password" minLength={8} required />
        {error && <div className="warning-banner">{error}</div>}
        {notice && <div className="privacy-banner">{notice}</div>}
        <button type="submit" className="primary-button" disabled={busy}>{busy ? 'Please wait...' : registerMode ? 'Create Account' : 'Sign In'} <ChevronRight /></button>
        <div className="auth-divider" aria-hidden="true"><span>or</span></div>
        <button type="button" className="google-button" onClick={() => { void handleGoogleSignIn() }} disabled={busy} aria-label="Sign in with Google">
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
            <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82Z" />
            <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24Z" />
            <path fill="#FBBC05" d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09Z" />
            <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96Z" />
          </svg>
          <span>{registerMode ? 'Continue with Google' : 'Sign in with Google'}</span>
        </button>
        {!registerMode && (
          <button type="button" className="text-button" onClick={() => { void handleReset() }} disabled={busy}>
            Forgot password?
          </button>
        )}
        <button type="button" className="text-button" onClick={() => { setError(''); setNotice(''); navigate(registerMode ? '/login' : '/register') }}>
          {registerMode ? 'Already have an account? Sign in' : 'New here? Create an account'}
        </button>
        <button type="button" className="text-button" onClick={() => setShowServer(!showServer)}>
          {showServer ? 'Hide Server URL' : 'Server Connection Settings'}
        </button>
        {showServer && (
          <div className="server-config">
            <label htmlFor="auth-server-url">Backend Server URL (USB or Wi-Fi IP)</label>
            <div className="add-contact">
              <input id="auth-server-url" value={serverUrl} onChange={e => setServerUrl(e.target.value)} placeholder="http://127.0.0.1:8000" aria-label="Backend Server URL" />
              <button type="button" onClick={() => { void saveAuthServer() }}>Test</button>
            </div>
          </div>
        )}
      </form>
    </div>
  )
}

function HomePage() {
  const navigate = useNavigate()
  const [userName, setUserName] = useState(localStorage.getItem('smartVisionName') || '')
  const [backendOnline, setBackendOnline] = useState(false)
  useEffect(() => {
    apiRequest<{ status: string }>('/api/health')
      .then(result => setBackendOnline(result.status === 'healthy'))
      .catch(() => setBackendOnline(false))
    apiRequest<{ profile?: { display_name?: string } }>('/api/auth/profile')
      .then(result => {
        const name = result.profile?.display_name || ''
        setUserName(name)
        if (name) localStorage.setItem('smartVisionName', name)
      })
      .catch(() => setUserName(localStorage.getItem('smartVisionName') || ''))
  }, [])
  const features = [
    { title: 'Object Detection', copy: 'Discover what is around you', icon: ScanLine, path: '/scan/objects', color: 'cyan' },
    { title: 'Text Reading', copy: 'Read documents and signs', icon: FileText, path: '/scan/text', color: 'purple' },
    { title: 'Currency Detection', copy: 'Identify Indian currency', icon: WalletCards, path: '/scan/currency', color: 'green' },
    { title: 'Face Recognition', copy: 'Recognize authorized contacts', icon: Smile, path: '/scan/faces', color: 'orange' },
  ]
  return (
    <AppLayout>
      <section className="welcome">
        <div><span className="eyebrow">Your vision assistant</span><h1>Welcome{userName ? `, ${userName}` : ''}</h1></div>
        <Sparkles className="welcome-spark" />
      </section>
      <section className="hero-panel">
        <VisionOrb />
        <div className="hero-copy"><span className={`status-pill ${backendOnline ? '' : 'offline'}`}><i /> {backendOnline ? 'BACKEND CONNECTED' : 'CONNECTING TO BACKEND'}</span><h2>Understand<br />what you see.</h2><p>Live camera assistance, powered by your vision models.</p></div>
        <button className="primary-button full" onClick={() => navigate('/scan')}>Start Live Scan <Camera /></button>
      </section>
      <section>
        <div className="section-heading"><h2>Vision Scanners</h2><button onClick={() => navigate('/scan')}>View all</button></div>
        <div className="feature-grid">
          {features.map(({ title, copy, icon: Icon, path, color }) => (
            <button key={title} className="feature-card" onClick={() => navigate(path)}>
              <span className={`feature-icon ${color}`}><Icon /></span><strong>{title}</strong><small>{copy}</small><ChevronRight />
            </button>
          ))}
        </div>
      </section>
      <section className="quick-section">
        <div className="section-heading"><h2>Mobility &amp; Voice</h2></div>
        <div className="quick-grid">
          <button onClick={() => navigate('/navigation')}><Compass /><span><strong>Navigation</strong><small>Guided assistance</small></span><ChevronRight /></button>
          <button onClick={() => navigate('/assistant')}><Mic /><span><strong>Voice Assistant</strong><small>Ask Smart Vision</small></span><ChevronRight /></button>
        </div>
      </section>
    </AppLayout>
  )
}

function CameraPreview({
  active,
  label = 'Camera preview',
  className = '',
  onVideoReady,
  onCameraError,
}: {
  active: boolean
  label?: string
  className?: string
  onVideoReady?: (video: HTMLVideoElement) => void
  onCameraError?: (message: string) => void
}) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const onCameraErrorRef = useRef(onCameraError)
  useEffect(() => {
    onCameraErrorRef.current = onCameraError
  }, [onCameraError])
  const [error, setError] = useState('')
  const [cameras, setCameras] = useState<Array<{ deviceId: string; label: string }>>([])
  const [deviceId, setDeviceId] = useState(() => localStorage.getItem('smartVisionCameraId') || '')
  const [activeDeviceId, setActiveDeviceId] = useState('')
  const [activeLabel, setActiveLabel] = useState('')
  useEffect(() => {
    if (!active) return
    let cancelled = false
    let stream: MediaStream | undefined
    const video = videoRef.current
    const connect = async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera API is unavailable. Use localhost or HTTPS.')
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            video: deviceId ? { deviceId: { exact: deviceId } } : { facingMode: { ideal: 'environment' } },
            audio: false,
          })
        } catch {
          if (!deviceId) throw new Error('Unable to access the camera. Check browser permission and device availability.')
          localStorage.removeItem('smartVisionCameraId')
          stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false })
        }
        if (cancelled) {
          stream.getTracks().forEach(track => track.stop())
          return
        }
        setError('')
        const track = stream.getVideoTracks()[0]
        const trackDeviceId = track?.getSettings?.().deviceId || ''
        setActiveDeviceId(trackDeviceId)
        setActiveLabel(track?.label || 'Camera connected')
        if (navigator.mediaDevices.enumerateDevices) {
          const all = await navigator.mediaDevices.enumerateDevices()
          if (!cancelled) {
            const videoInputs = all
              .filter(item => item.kind === 'videoinput')
              .map((item, index) => ({
                deviceId: item.deviceId,
                label: item.label || `Camera ${index + 1}`,
              }))
            setCameras(videoInputs)
          }
        }
        if (video) {
          video.srcObject = stream
          await video.play()
        }
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Camera permission was denied.'
        setError(message)
        onCameraErrorRef.current?.(message)
      }
    }
    void connect()
    return () => {
      cancelled = true
      stream?.getTracks().forEach(track => track.stop())
      if (video) video.srcObject = null
    }
  }, [active, deviceId])
  return (
    <div className={`camera-preview ${className}`} role="region" aria-label={label}>
      <video ref={videoRef} autoPlay playsInline muted onLoadedMetadata={() => {
        if (videoRef.current) onVideoReady?.(videoRef.current)
      }} />
      {!active && <div className="camera-placeholder"><Camera /><span>Camera is off</span></div>}
      {active && error && <div className="camera-error"><MicOff /><strong>Camera unavailable</strong><span>{error}</span></div>}
      {active && !error && <div className="scan-frame"><i /><i /><i /><i /><div className="scan-line" /></div>}
      {active && !error && (cameras.length > 1 || activeLabel) && (
        <div className="camera-device-bar">
          {cameras.length > 1 ? (
            <select
              className="camera-select"
              aria-label="Select camera device"
              value={deviceId || activeDeviceId}
              onChange={event => {
                const nextId = event.target.value
                localStorage.setItem('smartVisionCameraId', nextId)
                setDeviceId(nextId)
              }}
            >
              {cameras.map(cam => <option key={cam.deviceId} value={cam.deviceId}>{cam.label}</option>)}
            </select>
          ) : (
            <span className="camera-badge">{activeLabel}</span>
          )}
        </div>
      )}
    </div>
  )
}

function GeminiChatPanel({ context }: { context: string }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [answerFallback, setAnswerFallback] = useState('')
  const [lastAsked, setLastAsked] = useState('')
  const [busy, setBusy] = useState(false)
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const recRef = useRef<SpeechRecognitionLike | null>(null)

  useEffect(() => () => {
    recRef.current?.abort?.()
    recRef.current = null
    emitMicLock(false)
  }, [])

  const askGemini = async (rawQuery = question) => {
    const clean = rawQuery.trim()
    if (!clean || busy) return
    unlockSpeech()
    setError('')
    setBusy(true)
    setLastAsked(clean)
    try {
      let frame: Blob | null = null
      try {
        frame = await captureVisibleFrame(undefined, 800)
      } catch {
        frame = null
      }
      const lang = loadSettings().language || 'en'
      const res = await apiAskGemini(clean, context, lang, frame)
      if (!res.success) throw new Error(apiErrorMessage(res, 'Gemini could not answer right now.'))
      const text = res.voice_response || res.data?.answer || 'No response from Gemini.'
      setAnswer(text)
      setAnswerFallback(res.speech_fallback || '')
      setQuestion('')
      speak(text, res.speech_fallback)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to reach Gemini right now.'
      setError(msg)
      speak(msg)
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'gemini-ask' && detail.query) {
      setQuestion(detail.query)
      void askGemini(detail.query)
    }
  }))

  const toggleVoiceAsk = () => {
    if (listening) {
      recRef.current?.stop()
      recRef.current = null
      emitMicLock(false)
      setListening(false)
      return
    }
    const SpeechRec = getSpeechRecognitionCtor()
    if (!SpeechRec) {
      setError('Voice input is unavailable in this browser. Type your question instead.')
      return
    }
    unlockSpeech()
    emitMicLock(true)
    setListening(true)
    setError('')
    try {
      const rec = new SpeechRec()
      recRef.current = rec
      rec.lang = 'en-IN'
      rec.onresult = event => {
        const transcript = event.results[0]?.[0]?.transcript?.trim() || ''
        recRef.current = null
        setListening(false)
        emitMicLock(false)
        if (!transcript) return
        setQuestion(transcript)
        void askGemini(transcript)
      }
      rec.onerror = () => {
        recRef.current = null
        setListening(false)
        emitMicLock(false)
        setError('Could not hear your question. Try again or type below.')
      }
      rec.onend = () => {
        recRef.current = null
        setListening(false)
        emitMicLock(false)
      }
      rec.start()
    } catch {
      recRef.current = null
      setListening(false)
      emitMicLock(false)
    }
  }

  return (
    <GlassCard className="gemini-chat-card">
      <div className="gemini-chat-head">
        <span><Sparkles size={14} /> GEMINI AI CHAT ({context.toUpperCase()})</span>
        {answer && (
          <button type="button" className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(answer, answerFallback) }} aria-label="Speak Gemini answer">
            <Volume2 size={16} />
          </button>
        )}
      </div>
      {error && <div className="warning-banner">{error}</div>}
      {answer && (
        <div className="gemini-chat-answer" aria-live="polite">
          {lastAsked && <small>You: {lastAsked}</small>}
          <p>{answer}</p>
        </div>
      )}
      <div className="gemini-chat-row">
        <button
          type="button"
          className={`gemini-mic-btn ${listening ? 'active' : ''}`}
          onClick={toggleVoiceAsk}
          aria-pressed={listening}
          aria-label="Ask Gemini by voice"
        >
          {listening ? <MicOff size={18} /> : <Mic size={18} />}
        </button>
        <input
          value={question}
          onChange={e => setQuestion(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && void askGemini()}
          placeholder="Ask Gemini or say Hey Vision search..."
          aria-label="Ask Gemini question"
        />
        <button
          type="button"
          className="gemini-send-btn"
          disabled={busy || !question.trim()}
          onClick={() => { void askGemini() }}
          aria-label="Send Gemini question"
        >
          {busy ? '...' : <ChevronRight size={18} />}
        </button>
      </div>
    </GlassCard>
  )
}

function CurrencyScanner({ compact = false }: { compact?: boolean }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const [camera, setCamera] = useState(() => !compact && searchParams.get('autostart') === '1')
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [orb, setOrb] = useState<OrbState>('idle')
  const [result, setResult] = useState<{ denomination: number | null; currency?: string; currency_name?: string; country?: string | null; status: string; confidence: number | null; voice: string; fallback?: string } | null>(null)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
  const stopCamera = () => {
    setCamera(false)
    setVideo(null)
    lastSpoken.current = ''
  }
  useEffect(() => {
    if (compact || searchParams.get('autostart') !== '1') return
    const timer = window.setTimeout(() => {
      unlockSpeech()
      setError('')
      setResult(null)
      lastSpoken.current = ''
      setCamera(true)
      const next = new URLSearchParams(searchParams)
      next.delete('autostart')
      setSearchParams(next, { replace: true })
    }, 0)
    return () => window.clearTimeout(timer)
  }, [compact, searchParams, setSearchParams])
  useEffect(() => onVoiceAction(detail => {
    if (compact) return
    if (detail.action === 'scan') {
      lastSpoken.current = ''
      setError('')
      setCamera(true)
    } else if (detail.action === 'stop') {
      stopCamera()
      speak('Currency scan stopped.')
    } else if (detail.action === 'repeat' && result) {
      speak(result.voice, result.fallback)
    }
  }), [compact, result])
  useEffect(() => {
    if (!camera || !video) return
    let cancelled = false
    let timeout = 0
    const analyze = async () => {
      try {
        setOrb('processing')
        const image = await captureVisibleFrame(video, 800)
        const lang = encodeURIComponent(loadSettings().language || 'en')
        const response = await apiUpload<{ denomination: number | null; currency?: string; currency_name?: string; country?: string | null; status: string; confidence: number | null }>(
          `/api/vision/currency-detection?lang=${lang}`,
          image,
        )
        if (cancelled) return
        if (!response.success) throw new Error(apiErrorMessage(response, 'Currency detection failed.'))
        const data = response.data
        if (!data) throw new Error('The backend did not return currency details.')
        const voice = response.voice_response || 'Not money.'
        const fallback = response.speech_fallback
        setResult({ ...data, voice, fallback })
        setError(data.denomination && response.history_id === '' ? 'Cloud history is unavailable; this result remains on this device only.' : '')
        setOrb(data.denomination ? 'success' : 'idle')
        const key = `${data.status}:${data.currency || 'INR'}:${data.denomination ?? 'none'}`
        if (lastSpoken.current !== key) {
          lastSpoken.current = key
          speak(voice, fallback)
          if (data.denomination) saveHistory('Currency', voice, response.history_id || undefined)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Currency detection failed.')
          setOrb('error')
          setCamera(false)
          setVideo(null)
        }
      }
      if (!cancelled) timeout = window.setTimeout(analyze, 1000)
    }
    void analyze()
    return () => {
      cancelled = true
      window.clearTimeout(timeout)
    }
  }, [camera, video])
  return (
    <div className={compact ? 'currency-page compact' : 'currency-page'}>
      {!compact && <><span className="eyebrow">LIVE CURRENCY RECOGNITION</span><p className="page-lead">Show Indian or international money to the camera. The amount, currency, and country will be spoken aloud.</p></>}
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Live currency scan running' : 'Camera is off'}</span></div>
      <CameraPreview active={camera} label="Live currency detection camera" className="compact-preview" onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <GlassCard className="live-result">
        <VisionOrb state={orb} small />
        <div aria-live="polite"><span>DETECTED CURRENCY</span><strong>{result?.denomination ? ((result.currency && result.currency !== 'INR') ? `${result.denomination} ${result.currency}` : `₹${result.denomination}`) : (result?.status === 'Not Money' || result?.status === 'Unknown Currency') ? 'Not money' : 'Waiting for currency'}</strong>
          <small>{result ? result.voice : 'Tap Start Live Scan below to identify any banknote or coin.'}</small>
          {result?.denomination && (result.currency_name || result.country) && <small>{[result.currency_name, result.country].filter(Boolean).join(' · ')}</small>}
          {result?.confidence !== null && result?.confidence !== undefined && <small>Confidence: {Math.round(result.confidence * 100)}%</small>}
        </div>
        {result && <button className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(result.voice, result.fallback) }} aria-label="Speak currency result"><Volume2 size={18} /></button>}
      </GlassCard>
      <button className={`primary-button full thumb-cta ${camera ? 'danger-button' : ''}`} aria-pressed={camera} onClick={() => { unlockSpeech(); if (camera) { stopCamera() } else { setError(''); setResult(null); setCamera(true) } }}>{camera ? <><Square /> Stop Scan</> : <><ScanLine /> Start Live Scan</>}</button>
      {!compact && <GeminiChatPanel context="currency recognition" />}
    </div>
  )
}

function ScanPage() {
  const [mode, setMode] = useState<'objects' | 'currency'>('objects')
  const navigate = useNavigate()
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'scan') {
      navigate(`/scan/${mode}?autostart=1`)
    } else if (detail.action === 'scan-mode' && detail.mode) {
      setMode(detail.mode)
      speak(`Switched to ${detail.mode} scanner.`)
    }
  }), [mode, navigate])
  return (
    <AppLayout title="AI Vision Scanner" back>
      <div className="segmented">
        <button className={mode === 'objects' ? 'active' : ''} onClick={() => setMode('objects')}>Objects</button>
        <button className={mode === 'currency' ? 'active' : ''} onClick={() => setMode('currency')}>Currency</button>
      </div>
      {mode === 'objects' ? <ObjectScanner compact /> : <CurrencyScanner compact />}
      <div className="scan-shortcuts">
        <button className="secondary-button" onClick={() => navigate('/scan/text')}><FileText size={17} /> Text Reading</button>
        <button className="secondary-button" onClick={() => navigate('/scan/faces')}><Smile size={17} /> Face Match</button>
      </div>
    </AppLayout>
  )
}

function ObjectScanner({ compact = false }: { compact?: boolean }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const [camera, setCamera] = useState(() => !compact && searchParams.get('autostart') === '1')
  const [scanning, setScanning] = useState(() => !compact && searchParams.get('autostart') === '1')
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [orb, setOrb] = useState<OrbState>('idle')
  const [detections, setDetections] = useState<Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number; coverage_pct?: number; screen_text?: string }>>([])
  const [hasAnalyzed, setHasAnalyzed] = useState(false)
  const [sceneDescription, setSceneDescription] = useState('')
  const [sceneFallback, setSceneFallback] = useState('')
  const [enhanced, setEnhanced] = useState(() => (!compact && searchParams.get('autostart') === '1') || loadSettings().cloudSceneConsent)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
  useEffect(() => {
    if (compact || searchParams.get('autostart') !== '1') return
    const timer = window.setTimeout(() => {
      unlockSpeech()
      setError('')
      setDetections([])
      setHasAnalyzed(false)
      setSceneDescription('')
      setSceneFallback('')
      lastSpoken.current = ''
      setEnhanced(true)
      setCamera(true)
      setScanning(true)
      const next = new URLSearchParams(searchParams)
      next.delete('autostart')
      setSearchParams(next, { replace: true })
    }, 0)
    return () => window.clearTimeout(timer)
  }, [compact, searchParams, setSearchParams])
  useEffect(() => onVoiceAction(detail => {
    if (compact) return
    if (detail.action === 'scan') {
      lastSpoken.current = ''
      setError('')
      setCamera(true)
      setScanning(true)
    } else if (detail.action === 'stop') {
      setScanning(false)
      setOrb('idle')
      setCamera(false)
      setVideo(null)
      speak('Object scan stopped.')
    } else if (detail.action === 'repeat' && sceneDescription) {
      speak(sceneDescription, sceneFallback)
    }
  }), [compact, sceneDescription, sceneFallback])
  const toggle = () => {
    unlockSpeech()
    if (scanning) {
      setScanning(false)
      setOrb('idle')
      setCamera(false)
      setVideo(null)
      return
    }
    setError('')
    setDetections([])
    setHasAnalyzed(false)
    setSceneDescription('')
    setSceneFallback('')
    lastSpoken.current = ''
    setCamera(true)
    setScanning(true)
  }
  useEffect(() => {
    if (!scanning || !camera || !video) return
    let cancelled = false
    let timeout = 0
    const analyze = async () => {
      try {
        setOrb('processing')
        const image = await captureVisibleFrame(video, 800)
        const lang = encodeURIComponent(loadSettings().language || 'en')
        const response = await apiUpload<{
          objects?: Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number; coverage_pct?: number; screen_text?: string }>
          description?: string | null
        } | Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number; coverage_pct?: number; screen_text?: string }>>(
          `/api/vision/object-detection?enhanced=${enhanced}&lang=${lang}`,
          image,
        )
        if (cancelled) return
        if (!response.success) throw new Error(apiErrorMessage(response, 'Object detection failed.'))
        const found = Array.isArray(response.data) ? response.data : (response.data?.objects || [])
        setDetections(found)
        setHasAnalyzed(true)
        const scene = (!Array.isArray(response.data) ? response.data?.description : '') || response.voice_response || ''
        const fallback = response.speech_fallback || ''
        setSceneDescription(scene)
        setSceneFallback(fallback)
        setOrb(found.length || scene ? 'success' : 'scanning')
        const description = response.voice_response || 'No objects were detected clearly.'
        const resultKey = scene
          ? scene.trim().toLowerCase()
          : found.map(item => `${item.name}:${item.position}`).sort().join('|') || 'none'
        if (resultKey !== lastSpoken.current) {
          lastSpoken.current = resultKey
          saveHistory('Object', description, response.history_id || undefined)
          speak(description, fallback)
        }
        setError(response.history_id === '' ? 'Cloud history is unavailable; this result remains on this device only.' : '')
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Object detection failed.')
          setOrb('error')
          setScanning(false)
          setCamera(false)
          setVideo(null)
        }
      }
      if (!cancelled) timeout = window.setTimeout(analyze, enhanced ? 2500 : 1800)
    }
    void analyze()
    return () => {
      cancelled = true
      window.clearTimeout(timeout)
    }
  }, [scanning, camera, video, enhanced])
  return (
    <div>
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? (scanning ? 'Live detection running' : 'Camera preview active') : 'Camera is off'}</span></div>
      <CameraPreview active={camera} label="Live object detection preview" className={compact ? 'compact-preview' : ''} onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setScanning(false); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <label className="cloud-optin"><input type="checkbox" checked={enhanced} onChange={event => {
        const next = { ...loadSettings(), cloudSceneConsent: event.target.checked }
        localStorage.setItem(settingsStorageKey(), JSON.stringify(next))
        setEnhanced(event.target.checked)
      }} /><span><strong>Enhanced descriptions (optional)</strong><small>When enabled, camera frames are sent to Gemini to help recognize smaller or unusual items.</small></span></label>
      <div className="detection-status"><VisionOrb state={orb} small /><div><span>LIVE OBJECT DETECTION</span><strong>{scanning ? (sceneDescription ? 'Object identified' : `${detections.length} objects currently detected`) : 'Ready to scan'}</strong></div></div>
      <button className={`primary-button full thumb-cta ${scanning ? 'danger-button' : ''}`} aria-pressed={scanning} onClick={toggle}>{scanning ? <><Square /> Stop Live Scan</> : <><ScanLine /> Start Live Scan</>}</button>
      <div className="object-results" aria-live="polite">
        {sceneDescription && (
          <div className="scene-description">
            <div className="scene-head">
              <span>WHAT IS IN VIEW</span>
              <button className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(sceneDescription, sceneFallback) }} aria-label="Speak detected object description"><Volume2 size={17} /> Speak</button>
            </div>
            <p>{sceneDescription}</p>
          </div>
        )}
        {detections.length ? detections.slice(0, 8).map((item, index) => (
          <div className="object-result" key={`${item.name}-${index}`}>
            <strong>{item.name}</strong><span>{item.position}</span><small>{Math.round(item.confidence * 100)}% confidence{item.width_px && item.height_px ? ` · Image size ${item.width_px} × ${item.height_px} px` : ''}{item.coverage_pct ? ` · ${item.coverage_pct}% of view` : ''}{item.screen_text ? ` · Content: ${item.screen_text}` : ''}</small>
          </div>
        )) : <p>{scanning ? hasAnalyzed ? 'No objects were detected in the latest processed frame.' : 'Analyzing the camera image…' : 'Detected objects and their positions will appear here.'}</p>}
      </div>
      <p className="measurement-note">Pixel dimensions describe the image region, not real-world size. Physical measurement requires a known-size reference and camera calibration.</p>
      {!compact && <GeminiChatPanel context="object recognition" />}
    </div>
  )
}

function ObjectPage() {
  return <AppLayout title="Object Detection" back><ObjectScanner /></AppLayout>
}

function CurrencyPage() {
  return <AppLayout title="Currency Detection" back><CurrencyScanner /></AppLayout>
}

function TextPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [camera, setCamera] = useState(() => searchParams.get('autostart') === '1')
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [text, setText] = useState('')
  const [spokenVoice, setSpokenVoice] = useState('')
  const [spokenFallback, setSpokenFallback] = useState('')
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const autoScanRef = useRef(searchParams.get('autostart') === '1')
  const mountedRef = useRef(true)
  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
    }
  }, [])
  const capture = async (targetVideo?: HTMLVideoElement | null) => {
    unlockSpeech()
    setError('')
    setBusy(true)
    try {
      const file = await captureVisibleFrame(targetVideo || video || undefined)
      const lang = encodeURIComponent(loadSettings().language || 'en')
      const response = await apiUpload<{ extracted_text: string }>(`/api/vision/read-text?lang=${lang}`, file)
      if (!mountedRef.current) return
      if (!response.success) throw new Error(apiErrorMessage(response, 'Text reading failed.'))
      const extracted = response.data?.extracted_text || ''
      const voice = response.voice_response || 'No readable text found'
      setText(extracted)
      setSpokenVoice(voice)
      setSpokenFallback(response.speech_fallback || '')
      saveHistory('Text', extracted || 'No readable text found', response.history_id || undefined)
      if (response.history_id === '') setError('Cloud history is unavailable; this result remains on this device only.')
      speak(voice, response.speech_fallback)
    } catch (err) {
      if (mountedRef.current) setError(err instanceof Error ? err.message : 'Text reading failed.')
    } finally {
      if (mountedRef.current) setBusy(false)
    }
  }
  useEffect(() => {
    if (searchParams.get('autostart') !== '1') return
    const timer = window.setTimeout(() => {
      unlockSpeech()
      autoScanRef.current = true
      setError('')
      setCamera(true)
      const next = new URLSearchParams(searchParams)
      next.delete('autostart')
      setSearchParams(next, { replace: true })
    }, 0)
    return () => window.clearTimeout(timer)
  }, [searchParams, setSearchParams])
  useEffect(() => {
    if (!camera || !video || !autoScanRef.current) return
    autoScanRef.current = false
    const timer = window.setTimeout(() => {
      void capture(video)
    }, 350)
    return () => window.clearTimeout(timer)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [camera, video])
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'scan') {
      if (camera && video) {
        void capture(video)
      } else {
        autoScanRef.current = true
        setCamera(true)
      }
    } else if (detail.action === 'stop') {
      autoScanRef.current = false
      setCamera(false)
      setVideo(null)
      speak('Text reading stopped.')
    } else if (detail.action === 'repeat' && (spokenVoice || text)) {
      speak(spokenVoice || text, spokenFallback || text)
    }
  }))
  const copy = async () => {
    try {
      await navigator.clipboard?.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1200)
    } catch {
      setError('Unable to copy text to clipboard.')
    }
  }
  return (
    <AppLayout title="Text Reading" back>
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Camera active — point at text' : 'LIVE OCR · Camera off'}</span></div>
      <CameraPreview active={camera} label="Text reading preview" onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <div className="document-actions">
        <button className="secondary-button" aria-pressed={camera} onClick={() => { setError(''); if (camera) setVideo(null); setCamera(!camera) }}><Camera size={18} /> {camera ? 'Stop Camera' : 'Start Camera'}</button>
        <button className="primary-button" onClick={() => { void capture() }} disabled={busy}><ScanLine /> {busy ? 'Reading...' : 'Read Text'}</button>
      </div>
      <GlassCard className="text-result">
        <div className="result-heading">
          <strong>Extracted Text</strong>
          {text ? <button className="inline-clear" onClick={() => setText('')}>Clear</button> : <span>English</span>}
        </div>
        <p aria-live="polite">{text || 'Start the camera and tap Read Text to scan documents, signs, or labels.'}</p>
        {text && <div className="audio-controls"><button onClick={() => { unlockSpeech(); speak(spokenVoice || text, spokenFallback || text) }}><Volume2 /> Read Aloud</button><button onClick={() => window.speechSynthesis?.pause()}><Pause /> Pause</button><button onClick={() => window.speechSynthesis?.resume()}><Play /> Resume</button><button onClick={() => { void copy() }}>{copied ? <Check /> : <Copy />} {copied ? 'Copied' : 'Copy'}</button></div>}
      </GlassCard>
      <GeminiChatPanel context="text reading" />
    </AppLayout>
  )
}

function FacePage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const [camera, setCamera] = useState(false)
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [liveScan, setLiveScan] = useState(false)
  const [voiceListeningName, setVoiceListeningName] = useState(false)
  const [pendingVoiceEnroll, setPendingVoiceEnroll] = useState('')
  const [recognized, setRecognized] = useState(false)
  const [contact, setContact] = useState('')
  const [identity, setIdentity] = useState('')
  const [expression, setExpression] = useState('')
  const [bodyAction, setBodyAction] = useState('')
  const [actionGuidance, setActionGuidance] = useState('')
  const [faceVoice, setFaceVoice] = useState('')
  const [faceFallback, setFaceFallback] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [consent, setConsent] = useState(false)
  const [consentEnabled, setConsentEnabled] = useState(() => loadSettings().faceConsent)
  const [contacts, setContacts] = useState<Array<{ face_id: string; display_name: string }>>([])
  const enrollInputRef = useRef<HTMLInputElement>(null)
  const lastSpokenRef = useRef('')
  const busyRef = useRef(false)
  const nameRecognitionRef = useRef<SpeechRecognitionLike | null>(null)

  useEffect(() => {
    apiRequest<{ faces: Array<{ face_id: string; display_name: string }> }>('/api/vision/faces')
      .then(result => setContacts(result.faces || []))
      .catch(err => setError(err instanceof Error ? err.message : 'Unable to load enrolled contacts.'))
    return () => {
      nameRecognitionRef.current?.abort?.()
      nameRecognitionRef.current = null
      emitMicLock(false)
    }
  }, [])

  const recognizeFrame = async (targetVideo?: HTMLVideoElement | null, quietUnknown = false) => {
    if (!loadSettings().faceConsent) {
      setError('Enable Face recognition consent in Settings before scanning faces.')
      return
    }
    if (busyRef.current) return
    busyRef.current = true
    setError('')
    setBusy(true)
    try {
      const file = await captureVisibleFrame(targetVideo || video || undefined)
      const response = await apiUpload<{ identity: string; status: string; expression?: string; body_action?: string; action_guidance?: string }>(
        '/api/vision/face-recognition',
        file,
        { consent_confirmed: true, lang: loadSettings().language || 'en' },
      )
      if (!response.success) throw new Error(apiErrorMessage(response, 'Face recognition failed.'))
      const statusVal = response.data?.status || ''
      const name = response.data?.identity || 'Unknown Person'
      const expr = (response.data?.expression || '').trim()
      const bAction = (response.data?.body_action || '').trim()
      const actionHint = (response.data?.action_guidance || '').trim()
      const isKnown = statusVal === 'Known Person'
      const isNoFace = statusVal === 'No Face'
      const spoken = response.voice_response || (isNoFace ? 'No face detected. Check again.' : name)
      setIdentity(isNoFace ? 'No Face Detected' : name)
      setExpression(isNoFace ? '' : expr)
      setBodyAction(isNoFace ? '' : bAction)
      setActionGuidance(isNoFace ? '' : actionHint)
      setFaceVoice(spoken)
      setFaceFallback(response.speech_fallback || '')
      setRecognized(isKnown)
      const key = `${isKnown ? 'known' : isNoFace ? 'noface' : 'unknown'}:${name}:${expr}:${bAction}`
      if (!quietUnknown || lastSpokenRef.current !== key) {
        lastSpokenRef.current = key
        if (!isNoFace) saveHistory('Face', expr && expr !== 'neutral' ? `${name} (${expr})` : name, response.history_id || undefined)
        const promptHint = (!isKnown && !isNoFace)
          ? `${spoken} Say Hey Vision enroll followed by their name to save them.`
          : spoken
        speak(promptHint, (!isKnown && !isNoFace) ? `${response.speech_fallback || spoken} Say Hey Vision enroll followed by their name.` : response.speech_fallback)
      }
      if (!isNoFace && response.history_id === '') setError('Cloud history is unavailable; this result remains on this device only.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Face recognition failed.')
    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  const run = async () => {
    unlockSpeech()
    await recognizeFrame(video, false)
  }

  const enrollPerson = async (rawName: string, voiceConfirmed: boolean, targetVideo?: HTMLVideoElement | null) => {
    if (voiceConfirmed) {
      grantFaceConsentSetting()
      setConsentEnabled(true)
    } else if (!loadSettings().faceConsent) {
      setError('Enable Face recognition consent in Settings before enrolling faces.')
      return
    }
    const enrolledName = rawName.trim()
    if (!enrolledName) {
      setError('Enter the person’s name before enrolling.')
      enrollInputRef.current?.focus()
      return
    }
    if (!voiceConfirmed && !consent) {
      setError('Confirm that this person consented before enrolling their face.')
      return
    }
    setError('')
    setBusy(true)
    busyRef.current = true
    try {
      const file = await captureVisibleFrame(targetVideo || video || undefined)
      const response = await apiUpload<{ face_id?: string; display_name?: string }>(
        '/api/vision/enroll-face',
        file,
        {
          display_name: enrolledName,
          consent_confirmed: voiceConfirmed ? true : consent,
          recognition_consent: voiceConfirmed ? true : loadSettings().faceConsent,
        },
      )
      if (!response.success) throw new Error(apiErrorMessage(response, 'Face enrollment failed.'))
      const createdId = response.data?.face_id
      const createdName = response.data?.display_name || enrolledName
      setIdentity(createdName)
      setRecognized(true)
      setContact('')
      setConsent(false)
      lastSpokenRef.current = ''
      if (createdId) {
        setContacts(prev => [...prev.filter(item => item.face_id !== createdId), { face_id: createdId, display_name: createdName }])
      }
      const updated = await apiRequest<{ faces: Array<{ face_id: string; display_name: string }> }>('/api/vision/faces')
      setContacts(updated.faces || [])
      if (voiceConfirmed) {
        setLiveScan(true)
        speak(`${createdName} enrolled successfully. Scanning face now.`)
      } else {
        speak(`${createdName} enrolled. Scan again to verify.`)
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Face enrollment failed.'
      setError(message)
      if (voiceConfirmed) speak(message)
    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  const enroll = async () => enrollPerson(contact, false, video)

  const promptVoiceEnroll = () => {
    unlockSpeech()
    grantFaceConsentSetting()
    setConsentEnabled(true)
    setError('')
    setCamera(true)
    const SpeechRec = getSpeechRecognitionCtor()
    if (!SpeechRec) {
      setError('Voice name input is not supported in this browser. Type the name below and tap Enroll.')
      return
    }
    emitMicLock(true)
    setVoiceListeningName(true)
    speak('Say the person name to enroll.', undefined, () => {
      try {
        const recognition = new SpeechRec()
        nameRecognitionRef.current = recognition
        recognition.lang = 'en-IN'
        recognition.onresult = event => {
          const raw = event.results[0]?.[0]?.transcript || ''
          nameRecognitionRef.current = null
          setVoiceListeningName(false)
          emitMicLock(false)
          const spokenName = cleanSpokenPersonName(raw)
          if (!spokenName) {
            setError('Could not hear a name. Please try Voice Enroll again.')
            speak('I did not catch the name. Tap Enroll by Voice and say the name.')
            return
          }
          setContact(spokenName)
          setPendingVoiceEnroll(spokenName)
        }
        recognition.onerror = () => {
          nameRecognitionRef.current = null
          setVoiceListeningName(false)
          emitMicLock(false)
          setError('Could not capture voice name. Check microphone permission or type the name below.')
        }
        recognition.onend = () => {
          nameRecognitionRef.current = null
          setVoiceListeningName(false)
          emitMicLock(false)
        }
        recognition.start()
      } catch {
        nameRecognitionRef.current = null
        setVoiceListeningName(false)
        emitMicLock(false)
        setError('Unable to start microphone for name capture.')
      }
    })
  }

  useEffect(() => {
    const auto = searchParams.get('autostart') === '1'
    const enrollName = searchParams.get('enrollName')?.trim() || ''
    const voiceEnroll = searchParams.get('voiceEnroll') === '1'
    if (!auto && !enrollName && !voiceEnroll) return
    const timer = window.setTimeout(() => {
      unlockSpeech()
      grantFaceConsentSetting()
      setConsentEnabled(true)
      setCamera(true)
      if (enrollName) {
        setContact(enrollName)
        setPendingVoiceEnroll(enrollName)
      } else if (voiceEnroll) {
        promptVoiceEnroll()
      } else if (auto) {
        lastSpokenRef.current = ''
        setLiveScan(true)
      }
      const next = new URLSearchParams(searchParams)
      next.delete('autostart')
      next.delete('enrollName')
      next.delete('voiceEnroll')
      setSearchParams(next, { replace: true })
    }, 0)
    return () => window.clearTimeout(timer)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, setSearchParams])

  useEffect(() => {
    if (!pendingVoiceEnroll || !camera || !video) return
    const nameToEnroll = pendingVoiceEnroll
    const timer = window.setTimeout(() => {
      setPendingVoiceEnroll('')
      void enrollPerson(nameToEnroll, true, video)
    }, 350)
    return () => window.clearTimeout(timer)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingVoiceEnroll, camera, video])

  useEffect(() => {
    if (!liveScan || !camera || !video || voiceListeningName || pendingVoiceEnroll) return
    let cancelled = false
    let timeout = 0
    const tick = async () => {
      if (!cancelled && !busyRef.current) {
        await recognizeFrame(video, true)
      }
      if (!cancelled) {
        timeout = window.setTimeout(tick, 2000)
      }
    }
    timeout = window.setTimeout(tick, 450)
    return () => {
      cancelled = true
      window.clearTimeout(timeout)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [liveScan, camera, video, voiceListeningName, pendingVoiceEnroll])

  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'voice-enroll') {
      grantFaceConsentSetting()
      setConsentEnabled(true)
      setCamera(true)
      if (detail.name) {
        setContact(detail.name)
        setPendingVoiceEnroll(detail.name)
      } else {
        promptVoiceEnroll()
      }
    } else if (detail.action === 'scan') {
      lastSpokenRef.current = ''
      grantFaceConsentSetting()
      setConsentEnabled(true)
      setCamera(true)
      setLiveScan(true)
    } else if (detail.action === 'stop') {
      setLiveScan(false)
      setCamera(false)
      setVideo(null)
      speak('Face scan stopped.')
    } else if (detail.action === 'repeat' && (faceVoice || identity)) {
      speak(faceVoice || identity, faceFallback || identity)
    }
  }))

  const removeContact = async (faceId: string) => {
    setError('')
    try {
      const response = await apiRequest<{ success: boolean; voice_response?: string }>(`/api/vision/delete-face/${faceId}`, { method: 'DELETE' })
      if (!response.success) throw new Error(response.voice_response || 'Unable to delete face profile.')
      setContacts(prev => prev.filter(person => person.face_id !== faceId))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to delete face profile.')
    }
  }
  return (
    <AppLayout title="Face Recognition" back>
      <div className="privacy-banner"><ShieldCheck /><span><strong>Private face matching</strong><small>Only your enrolled contacts are matched. Enroll a person with their voice or typed consent.</small></span></div>
      {!consentEnabled && (
        <div className="warning-banner">
          Face matching is off until you enable consent.
          <button className="inline-clear" onClick={() => { grantFaceConsentSetting(); setConsentEnabled(true); setCamera(true); setLiveScan(true) }}>Enable Now</button>
          <button className="inline-clear" onClick={() => navigate('/settings')}>Open Settings</button>
        </div>
      )}
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? (liveScan ? 'Live face matching active' : 'Camera active') : 'FACE RECOGNITION · Camera off'}</span></div>
      <CameraPreview active={camera} label="Face recognition preview" onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setLiveScan(false); setCamera(false) }} />
      <div className="face-frame"><div /><span>{recognized ? 'MATCH FOUND' : 'FACE SCANNING FRAME'}</span></div>
      {error && <div className="warning-banner">{error}</div>}
      <div className="document-actions">
        <button className="secondary-button" aria-pressed={camera} onClick={() => { setError(''); if (camera) { setLiveScan(false); setVideo(null) } setCamera(!camera) }}><Camera size={18} /> {camera ? 'Stop Camera' : 'Start Camera'}</button>
        <button className="primary-button" onClick={() => { void run() }} disabled={busy}><ScanLine /> {busy ? 'Scanning...' : 'Recognize Face'}</button>
      </div>
      <div className="face-voice-actions">
        <button
          type="button"
          className={`secondary-button ${liveScan ? 'active-live' : ''}`}
          aria-pressed={liveScan}
          onClick={() => {
            unlockSpeech()
            if (liveScan) {
              setLiveScan(false)
            } else {
              grantFaceConsentSetting()
              setConsentEnabled(true)
              lastSpokenRef.current = ''
              setCamera(true)
              setLiveScan(true)
            }
          }}
        >
          <ScanLine size={18} /> {liveScan ? 'Stop Live Match' : 'Start Live Match'}
        </button>
        <button
          type="button"
          className="primary-button"
          disabled={busy || voiceListeningName}
          onClick={promptVoiceEnroll}
        >
          <Mic size={18} /> {voiceListeningName ? 'Listening Name...' : 'Enroll by Voice'}
        </button>
      </div>
      <GlassCard className="face-result">
        <div aria-live="polite">
          <strong>{recognized ? identity : identity || 'No recognized contact yet'}</strong>
          {(expression || bodyAction) && <small className="face-expression">{[expression ? `Face: ${expression}` : '', bodyAction ? `Action: ${bodyAction}` : '', actionGuidance].filter(Boolean).join(' · ')}</small>}
          <small>{faceVoice || (recognized ? 'Matched against your enrolled contacts' : identity === 'Unknown Person' ? 'Not in your enrolled contacts yet — say "Hey Vision enroll [name]" or tap Enroll by Voice.' : 'Recognition results are based on your saved face profiles.')}</small>
        </div>
        {faceVoice && <button className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(faceVoice, faceFallback) }} aria-label="Speak face result"><Volume2 size={18} /></button>}
        {!recognized && identity === 'Unknown Person' && (
          <button className="inline-clear" onClick={() => enrollInputRef.current?.focus()}>Enroll Name</button>
        )}
      </GlassCard>
      <GlassCard className="contact-manager">
        <div className="section-heading"><h2>Enrolled Contacts</h2><span>{contacts.length}</span></div>
        {contacts.map(person => (
          <div className="contact-row" key={person.face_id}>
            <span>{person.display_name.slice(0, 2).toUpperCase()}</span>
            <div><strong>{person.display_name}</strong><small>Enrolled for this account</small></div>
            <button className="contact-delete" onClick={() => { void removeContact(person.face_id) }} aria-label={`Delete ${person.display_name}`}><Trash2 size={16} /></button>
          </div>
        ))}
        {!contacts.length && <p className="page-lead">No contacts enrolled for this account.</p>}
        <div className="add-contact"><input ref={enrollInputRef} value={contact} onChange={e => setContact(e.target.value)} onKeyDown={e => e.key === 'Enter' && void enroll()} placeholder="Person's name (type or say Enroll by Voice)" aria-label="Person's name" /><button onClick={() => { void enroll() }} disabled={busy}>{busy ? 'Saving...' : 'Enroll'}</button></div>
        <label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I confirm this person has agreed to face enrollment (Voice Enroll confirms verbally).</label>
      </GlassCard>
      <GeminiChatPanel context="face recognition" />
    </AppLayout>
  )
}

function NavigationPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [active, setActive] = useState(() => searchParams.get('autostart') === '1')
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [camera, setCamera] = useState(() => searchParams.get('autostart') === '1')
  const [direction, setDirection] = useState('Start guidance to analyze the camera view.')
  const [navFallback, setNavFallback] = useState('')
  const [details, setDetails] = useState<{ left_obstacles: number; center_obstacles: number; right_obstacles: number } | null>(null)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
  const lastSpokenAt = useRef(0)
  const frameTick = useRef(0)
  useEffect(() => {
    if (searchParams.get('autostart') !== '1') return
    const timer = window.setTimeout(() => {
      unlockSpeech()
      setDetails(null)
      lastSpoken.current = ''
      setError('')
      setActive(true)
      setCamera(true)
      const next = new URLSearchParams(searchParams)
      next.delete('autostart')
      setSearchParams(next, { replace: true })
    }, 0)
    return () => window.clearTimeout(timer)
  }, [searchParams, setSearchParams])
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'scan') {
      lastSpoken.current = ''
      setError('')
      setActive(true)
      setCamera(true)
    } else if (detail.action === 'stop') {
      setActive(false)
      setCamera(false)
      setVideo(null)
      setDirection('Guidance stopped.')
      setNavFallback('')
      lastSpoken.current = ''
      speak('Navigation stopped.')
    } else if (detail.action === 'repeat' && direction) {
      speak(direction, navFallback)
    }
  }), [direction, navFallback])
  const toggle = async () => {
    unlockSpeech()
    const next = !active
    setActive(next)
    setError('')
    if (!next) {
      setCamera(false)
      setVideo(null)
      setDirection('Guidance stopped.')
      setNavFallback('')
      lastSpoken.current = ''
      return
    }
    setDetails(null)
    lastSpoken.current = ''
    setCamera(true)
  }
  useEffect(() => {
    if (!active || !camera || !video) return
    let cancelled = false
    let timeout = 0
    const analyze = async () => {
      try {
        const tick = frameTick.current
        frameTick.current += 1
        const image = await captureVisibleFrame(video, 512)
        const lang = encodeURIComponent(loadSettings().language || 'en')
        const detail = tick % 3 === 0 ? 1 : 0
        const response = await apiUpload<{ direction: string; guidance: string; left_obstacles: number; center_obstacles: number; right_obstacles: number }>(
          `/api/vision/navigation?lang=${lang}&detail=${detail}`,
          image,
        )
        if (cancelled) return
        if (!response.success || !response.data) throw new Error(apiErrorMessage(response, 'Navigation analysis failed.'))
        const guidance = response.data.guidance || response.voice_response || 'No guidance was returned.'
        const fallback = response.speech_fallback || ''
        setDirection(guidance)
        setNavFallback(fallback)
        setDetails(response.data)
        const now = Date.now()
        const centerBlocked = (response.data.center_obstacles || 0) > 0
        if (centerBlocked) navigator.vibrate?.([140, 70, 140])
        if (guidance !== lastSpoken.current || (centerBlocked && now - lastSpokenAt.current > 4000)) {
          lastSpoken.current = guidance
          lastSpokenAt.current = now
          speak(guidance, fallback)
          saveHistory('Navigation', guidance, response.history_id || undefined)
        }
        setError(response.history_id === '' ? 'Cloud history is unavailable; this result remains on this device only.' : '')
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Navigation analysis failed.')
          setActive(false)
          setCamera(false)
          setVideo(null)
        }
      }
      if (!cancelled) timeout = window.setTimeout(analyze, 600)
    }
    void analyze()
    return () => {
      cancelled = true
      window.clearTimeout(timeout)
    }
  }, [active, camera, video])
  return (
    <AppLayout title="Navigation Assistance" back>
      <div className="warning-banner">Camera-based guidance can miss hazards. Do not rely on it as your only navigation or safety aid.</div>
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Live guidance running' : 'Camera is off'}</span></div>
      <CameraPreview active={camera} label="Live navigation camera" onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setActive(false); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <GlassCard className="nav-status-card">
        <div className="nav-status" aria-live="polite"><span className={active ? 'live-dot' : ''}/><div><small>LIVE CAMERA ANALYSIS</small><strong>{direction}</strong></div><button className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(direction, navFallback) }} aria-label="Speak navigation guidance"><Volume2 size={18} /></button></div>
        {details && <div className="navigation-counts"><span>Left: {details.left_obstacles}</span><span>Ahead: {details.center_obstacles}</span><span>Right: {details.right_obstacles}</span></div>}
      </GlassCard>
      <button className={`primary-button full thumb-cta ${active ? 'danger-button' : ''}`} aria-pressed={active} onClick={toggle}>{active ? <Square /> : <Compass />}{active ? 'Stop Live Guidance' : 'Start Live Guidance'}</button>
      <GeminiChatPanel context="navigation assistance" />
    </AppLayout>
  )
}

function AssistantPage() {
  const [state, setState] = useState<OrbState>('idle')
  const [input, setInput] = useState('')
  const [response, setResponse] = useState('Tap the microphone or type a question to begin.')
  const [responseFallback, setResponseFallback] = useState('')
  const [camera, setCamera] = useState(false)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  useEffect(() => () => {
    recognitionRef.current?.stop()
    recognitionRef.current = null
    emitMicLock(false)
  }, [])
  const ask = async (text = input) => {
    unlockSpeech()
    if (!text.trim()) return
    setState('processing')
    try {
      let answer = 'I can help you navigate Smart Vision. Activate the camera and ask about obstacles, objects, text, currency, faces, navigation, or what is in front of you.'
      let fallback = ''
      const lower = text.toLowerCase()
      const endpoint =
        /(obstacle|danger|hazard|block|warning)/i.test(lower) ? '/api/vision/obstacle-detection' :
        /(object|detect|around|things)/i.test(lower) ? '/api/vision/object-detection' :
        /(currency|money|note|rupee|cash|bill)/i.test(lower) ? '/api/vision/currency-detection' :
        /(read|text|sign|label|document|ocr)/i.test(lower) ? '/api/vision/read-text' :
        /(navigat|path|walk|way|direction|clear)/i.test(lower) ? '/api/vision/navigation' :
        /(face|who|person|recognize)/i.test(lower) ? '/api/vision/face-recognition' :
        /(front|see|look|scene|surround|describe|what)/i.test(lower) ? '/api/vision/scene-understanding' :
        null

      if (endpoint) {
        const file = await captureVisibleFrame()
        const lang = loadSettings().language || 'en'
        const isFace = endpoint === '/api/vision/face-recognition'
        const target = isFace ? endpoint : `${endpoint}?lang=${encodeURIComponent(lang)}`
        const fields: Record<string, string | boolean> = isFace ? { consent_confirmed: loadSettings().faceConsent, lang } : {}
        const vision = await apiUpload<{ description?: string; guidance?: string; extracted_text?: string }>(target, file, fields)
        if (!vision.success) throw new Error(vision.voice_response || 'Vision request failed.')
        answer = vision.voice_response || vision.data?.description || vision.data?.guidance || vision.data?.extracted_text || answer
        fallback = vision.speech_fallback || ''
      }
      setResponse(answer)
      setResponseFallback(fallback)
      setState('speaking')
      speak(answer, fallback)
      setInput('')
    } catch (err) {
      const answer = err instanceof Error ? err.message : 'The voice assistant failed.'
      setResponse(answer)
      setResponseFallback('')
      setState('error')
      speak(answer)
    }
  }
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'gemini-ask' && detail.query) {
      void ask(detail.query)
    } else if (detail.action === 'scan') {
      setCamera(true)
      void ask('describe what is in front of me')
    } else if (detail.action === 'stop') {
      recognitionRef.current?.stop()
      recognitionRef.current = null
      emitMicLock(false)
      setCamera(false)
      setState('idle')
      speak('Assistant stopped.')
    } else if (detail.action === 'repeat' && response) {
      speak(response, responseFallback)
    }
  }))
  const toggleVoice = () => {
    if (state === 'listening') {
      recognitionRef.current?.stop()
      recognitionRef.current = null
      emitMicLock(false)
      setState('idle')
      return
    }
    const SpeechRec = getSpeechRecognitionCtor()
    if (!SpeechRec) {
      setResponse('Voice input is not supported by this browser. Type your question instead.')
      setState('error')
      return
    }
    try {
      emitMicLock(true)
      const recognition = new SpeechRec()
      recognitionRef.current = recognition
      recognition.lang = 'en-IN'
      recognition.onresult = event => {
        const transcript = event.results[0]?.[0]?.transcript
        recognitionRef.current = null
        emitMicLock(false)
        if (!transcript) {
          setResponse('I could not understand that. Please try again or type your question.')
          setState('error')
          return
        }
        setInput(transcript)
        void ask(transcript)
      }
      recognition.onerror = () => {
        recognitionRef.current = null
        emitMicLock(false)
        setResponse('Voice input failed. Check microphone permission or type your question.')
        setState('error')
      }
      setState('listening')
      recognition.start()
    } catch (err) {
      recognitionRef.current = null
      emitMicLock(false)
      setResponse(err instanceof Error ? err.message : 'Unable to start microphone input.')
      setState('error')
    }
  }
  return (
    <AppLayout title="AI Voice Assistant" back>
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Camera active' : 'Camera off'}</span><button aria-pressed={camera} onClick={() => setCamera(!camera)}>{camera ? 'Stop Camera' : 'Activate Camera'}</button></div>
      {camera && <CameraPreview active={camera} label="Assistant camera preview" className="compact-preview" onCameraError={() => setCamera(false)} />}
      <div className="assistant-stage"><VisionOrb state={state} /><div className="audio-wave">{Array.from({ length: 16 }).map((_, i) => <i key={i} style={{ height: `${10 + (i % 6) * 5}px` }} />)}</div></div>
      <GlassCard className="assistant-response"><span>SMART VISION</span><p aria-live="polite">{response}</p></GlassCard>
      <button className="mic-button" aria-label="Toggle voice input" aria-pressed={state === 'listening'} onClick={toggleVoice}>{state === 'listening' ? <MicOff /> : <Mic />}</button>
      <div className="assistant-input"><input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && void ask()} placeholder="Type a question..." aria-label="Ask Smart Vision" /><button onClick={() => { void ask() }} aria-label="Send question"><ChevronRight /></button></div>
      <button className="text-button repeat" onClick={() => { unlockSpeech(); speak(response, responseFallback) }}><RotateCcw /> Repeat response</button>
    </AppLayout>
  )
}

function HistoryPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [items, setItems] = useState<HistoryItem[]>(getHistory)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('All')
  const [confirm, setConfirm] = useState(false)
  const [historyError, setHistoryError] = useState('')
  useEffect(() => {
    if (!getToken()) return
    apiRequest<{ success: boolean; history: Array<{ history_id: string; module: string; data: unknown; voice_response: string; created_at: string }> }>(
      '/api/history',
    ).then(result => {
      const mapped = (result.history || []).map(item => {
        const moduleName = item.module || ''
        const category = moduleName.includes('object') ? 'Object'
          : moduleName.includes('currency') ? 'Currency'
          : moduleName.includes('text') ? 'Text'
          : moduleName.includes('face') ? 'Face'
          : 'Navigation'
        return {
          id: item.history_id,
          category,
          result: item.voice_response || JSON.stringify(item.data),
          date: item.created_at || new Date().toISOString(),
          remote: true,
        }
      })
      const local = getHistory()
      const merged = [...local, ...mapped.filter(item => !local.some(saved => saved.id === item.id))]
      setItems(merged)
      if (searchParams.get('autostart') === '1') {
        const summary = merged.length
          ? merged.slice(0, 3).map(entry => `${entry.category}: ${entry.result}`).join('. ')
          : 'Your scan history is empty.'
        speak(summary)
      }
    }).catch(err => {
      setHistoryError(err instanceof Error ? `Cloud history unavailable: ${err.message}` : 'Cloud history is unavailable.')
      if (searchParams.get('autostart') === '1') {
        const local = getHistory()
        speak(local.length ? local.slice(0, 3).map(entry => `${entry.category}: ${entry.result}`).join('. ') : 'Your scan history is empty.')
      }
    }).finally(() => {
      if (searchParams.get('autostart') === '1') {
        const next = new URLSearchParams(searchParams)
        next.delete('autostart')
        setSearchParams(next, { replace: true })
      }
    })
  }, [searchParams, setSearchParams])
  const categories = ['All', 'Object', 'Currency', 'Text', 'Face', 'Navigation']
  const visible = items.filter(i => (filter === 'All' || i.category === filter) && i.result.toLowerCase().includes(query.toLowerCase()))
  const clear = async () => {
    localStorage.removeItem(historyStorageKey())
    const remoteItems = items.filter(item => item.remote)
    const failedIds = new Set<string>()
    if (remoteItems.length) {
      const results = await Promise.allSettled(remoteItems.map(item => apiRequest(`/api/history/${item.id}`, { method: 'DELETE' })))
      results.forEach((result, index) => {
        if (result.status === 'rejected') {
          failedIds.add(remoteItems[index].id)
        }
      })
      if (failedIds.size > 0) {
        setHistoryError('Some cloud history could not be deleted. Try again later.')
      }
    }
    setItems(remoteItems.filter(item => failedIds.has(item.id)))
    setConfirm(false)
  }
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'history-filter' && detail.filter) {
      setFilter(detail.filter)
      speak(`Showing ${detail.filter} history.`)
    } else if (detail.action === 'history-clear') {
      void clear()
      speak('Scan history cleared.')
    } else if (detail.action === 'history-read' || detail.action === 'repeat') {
      const summary = visible.length
        ? visible.slice(0, 3).map(entry => `${entry.category}: ${entry.result}`).join('. ')
        : 'Your scan history is empty.'
      speak(summary)
    }
  }))
  return (
    <AppLayout title="Scan History">
      <div className="search-box">
        <Search />
        <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search history" aria-label="Search history" />
        {query && <button className="search-clear" onClick={() => setQuery('')} aria-label="Clear search"><X size={16} /></button>}
      </div>
      <div className="filter-row">{categories.map(c => <button key={c} className={filter === c ? 'active' : ''} onClick={() => setFilter(c)}>{c}</button>)}</div>
      {historyError && <div className="warning-banner">{historyError}</div>}
      <div className="history-list">{visible.length ? visible.map(item => <GlassCard key={item.id} className="history-card"><span className={`history-icon ${item.category.toLowerCase()}`}>{item.category === 'Currency' ? <WalletCards /> : item.category === 'Text' ? <FileText /> : item.category === 'Face' ? <Smile /> : <ScanLine />}</span><div><small>{item.category}</small><strong>{item.result}</strong><time>{new Date(item.date).toLocaleString()}</time></div></GlassCard>) : <div className="empty-state"><History /><strong>No scans found</strong><span>Completed scans for this account will appear here.</span></div>}</div>
      {items.length > 0 && <button className="secondary-button full" onClick={() => setConfirm(true)}>Clear History</button>}
      {confirm && <div className="modal-backdrop" onClick={() => setConfirm(false)} onKeyDown={e => e.key === 'Escape' && setConfirm(false)}><div className="confirm-dialog" role="dialog" aria-modal="true" aria-label="Confirm clear history" onClick={e => e.stopPropagation()}><strong>Clear all history?</strong><p>This removes scan records saved for this account.</p><div><button onClick={() => setConfirm(false)}>Cancel</button><button className="danger" onClick={clear}>Clear</button></div></div></div>}
    </AppLayout>
  )
}

function ProfilePage() {
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(localStorage.getItem('smartVisionName') || '')
  const [email, setEmail] = useState(localStorage.getItem('smartVisionEmail') || '')
  const [error, setError] = useState('')
  useEffect(() => {
    if (!getToken()) return
    apiRequest<{ success: boolean; email: string; profile: { display_name?: string } }>('/api/auth/profile')
      .then(result => {
        const displayName = result.profile?.display_name || ''
        setName(displayName)
        setEmail(result.email || '')
        if (displayName) localStorage.setItem('smartVisionName', displayName)
        if (result.email) localStorage.setItem('smartVisionEmail', result.email)
      })
      .catch(err => setError(err instanceof Error ? err.message : 'Unable to load account details.'))
  }, [])
  const saveProfile = async (overrideName?: string) => {
    const candidate = (overrideName ?? name).trim()
    if (!candidate) {
      setError('Display name cannot be empty.')
      return
    }
    setError('')
    try {
      if (getToken()) await apiRequest('/api/auth/profile', { method: 'PUT', body: JSON.stringify({ display_name: candidate }) })
      localStorage.setItem('smartVisionName', candidate)
      setName(candidate)
      setEditing(false)
      if (overrideName) speak(`Profile name updated to ${candidate}.`)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to save profile.'
      setError(msg)
      if (overrideName) speak(msg)
    }
  }
  useEffect(() => onVoiceAction(detail => {
    if (detail.action === 'profile-name' && detail.name) {
      setName(detail.name)
      void saveProfile(detail.name)
    }
  }))
  const signOut = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' })
    } catch (err) {
      console.warn('Server sign-out failed; clearing this browser session.', err)
    } finally {
      clearSession()
      navigate('/login', { replace: true })
    }
  }
  return (
    <AppLayout title="Profile">
      <div className="profile-hero"><div className="avatar">{initialsFor(name || email)}</div><div><span>YOUR ACCOUNT</span><strong>{name || 'Account holder'}</strong><small>{email || 'Loading account email…'}</small></div><button className="icon-button" onClick={() => setEditing(true)} aria-label="Edit profile"><Settings /></button></div>
      {error && <div className="warning-banner">{error}</div>}
      <GlassCard className="settings-card"><button onClick={() => setEditing(true)}><CircleUserRound /><span><strong>Edit profile</strong><small>Personal information</small></span><ChevronRight /></button><button onClick={() => navigate('/settings')}><Settings /><span><strong>App Settings</strong><small>Voice, accessibility, and privacy</small></span><ChevronRight /></button></GlassCard>
      {editing && <div className="modal-backdrop" onClick={() => setEditing(false)} onKeyDown={e => e.key === 'Escape' && setEditing(false)}><form className="confirm-dialog" role="dialog" aria-modal="true" aria-label="Edit profile" onClick={e => e.stopPropagation()} onSubmit={e => { e.preventDefault(); void saveProfile() }}><strong>Edit Profile</strong><input value={name} onChange={e => setName(e.target.value)} aria-label="Profile name" />{error && <p>{error}</p>}<div><button type="button" onClick={() => setEditing(false)}>Cancel</button><button type="submit" className="primary">Save</button></div></form></div>}
      <button className="secondary-button full sign-out-button" onClick={() => { void signOut() }}>Sign out</button>
    </AppLayout>
  )
}

type BeforeInstallPromptEventLike = Event & {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

function SettingsPage() {
  const navigate = useNavigate()
  const [settings, setSettings] = useState<AppSettings>(loadSettings)
  const [error, setError] = useState('')
  const [serverUrl, setServerUrl] = useState(() => getCustomApiUrl() || getApiUrl())
  const [serverNotice, setServerNotice] = useState('')
  const [installEvent, setInstallEvent] = useState<BeforeInstallPromptEventLike | null>(null)
  const [installedApp, setInstalledApp] = useState(() =>
    isNativeAndroidApp() || window.matchMedia?.('(display-mode: standalone)').matches,
  )
  useEffect(() => {
    const onPrompt = (event: Event) => {
      event.preventDefault()
      setInstallEvent(event as BeforeInstallPromptEventLike)
    }
    const onInstalled = () => {
      setInstalledApp(true)
      setInstallEvent(null)
    }
    window.addEventListener('beforeinstallprompt', onPrompt)
    window.addEventListener('appinstalled', onInstalled)
    return () => {
      window.removeEventListener('beforeinstallprompt', onPrompt)
      window.removeEventListener('appinstalled', onInstalled)
    }
  }, [])
  useEffect(() => {
    if (!getToken()) return
    apiRequest<{ success: boolean; preferences?: { language?: string; voice_enabled?: boolean; speech_rate?: number } }>('/api/auth/preferences')
      .then(res => {
        if (!res.preferences) return
        setSettings(prev => {
          const next: AppSettings = {
            ...prev,
            language: res.preferences?.language || prev.language,
            voice: res.preferences?.voice_enabled ?? prev.voice,
            speed: res.preferences?.speech_rate !== undefined
              ? Math.round(((res.preferences.speech_rate - 0.5) / 1.5) * 100)
              : prev.speed,
          }
          localStorage.setItem(settingsStorageKey(), JSON.stringify(next))
          return next
        })
      })
      .catch(err => setError(err instanceof Error ? `Cloud preferences unavailable: ${err.message}` : 'Cloud preferences are unavailable.'))
  }, [])
  const update = <K extends keyof AppSettings>(key: K, value: AppSettings[K]) => {
    const next = { ...settings, [key]: value }
    setSettings(next)
    localStorage.setItem(settingsStorageKey(), JSON.stringify(next))
    applyAccessibilitySettings(next)
    if (getToken() && (key === 'voice' || key === 'speed' || key === 'language')) {
      const rate = Math.max(0.5, Math.min(2, Number((0.5 + (next.speed / 100) * 1.5).toFixed(2))))
      apiRequest('/api/auth/preferences', {
        method: 'PUT',
        body: JSON.stringify({
          language: next.language,
          voice_enabled: next.voice,
          speech_rate: rate,
        }),
      }).then(() => setError('')).catch(err => setError(err instanceof Error ? `Could not save cloud preferences: ${err.message}` : 'Could not save cloud preferences.'))
    }
  }
  useEffect(() => { applyAccessibilitySettings(settings) }, [settings])
  useEffect(() => {
    const onSettingsSync = () => setSettings(loadSettings())
    window.addEventListener(SETTINGS_UPDATED_EVENT, onSettingsSync)
    return () => window.removeEventListener(SETTINGS_UPDATED_EVENT, onSettingsSync)
  }, [])
  const saveServer = async () => {
    setServerNotice('')
    setCustomApiUrl(serverUrl)
    try {
      const res = await apiRequest<{ status: string }>('/api/health')
      setServerNotice(res.status === 'healthy' ? `Connected to ${getApiUrl()}` : `Reached ${getApiUrl()}`)
    } catch (err) {
      setServerNotice(err instanceof Error ? `Saved ${getApiUrl()}, check connection: ${err.message}` : 'Unable to reach backend URL.')
    }
  }
  const triggerInstall = async () => {
    if (!installEvent) return
    await installEvent.prompt()
    const choice = await installEvent.userChoice
    if (choice.outcome === 'accepted') setInstalledApp(true)
    setInstallEvent(null)
  }
  const clearData = () => {
    const historyKey = historyStorageKey()
    const settingsKey = settingsStorageKey()
    if (getToken()) apiRequest('/api/auth/logout', { method: 'POST' }).catch(() => undefined)
    localStorage.removeItem(historyKey)
    localStorage.removeItem(settingsKey)
    clearSession()
    applyAccessibilitySettings(DEFAULT_SETTINGS)
    navigate('/', { replace: true })
  }
  return (
    <AppLayout title="Settings" back>
      {error && <div className="warning-banner" role="alert">{error}</div>}
      <SettingSection title="VOICE SETTINGS">
        <SettingToggle label="Voice feedback" checked={settings.voice} onChange={v => update('voice', v)} />
        <SettingRange label="Speech volume" value={settings.volume} onChange={v => update('volume', v)} />
        <SettingRange label="Speech speed" value={settings.speed} onChange={v => update('speed', v)} />
        <SettingSelect label="Language" value={settings.language} options={LANGUAGE_OPTIONS.map(opt => ({ label: opt.label, value: opt.value }))} onChange={v => update('language', v)} />
        <div className="server-config">
          <label htmlFor="owner-voice-key">My Voice Lock Word (optional — e.g. say &quot;Hey Vision Prasad ...&quot;)</label>
          <input
            id="owner-voice-key"
            className="owner-voice-input"
            value={settings.ownerVoiceKeyword || ''}
            onChange={e => update('ownerVoiceKeyword', e.target.value)}
            placeholder="Optional personal word (leave blank for Hey Vision)"
            aria-label="Personal voice wake keyword"
          />
        </div>
      </SettingSection>
      <SettingSection title="ACCESSIBILITY">
        <SettingToggle label="High contrast mode" checked={settings.contrast} onChange={v => update('contrast', v)} />
        <SettingToggle label="Reduce motion" checked={settings.motion} onChange={v => update('motion', v)} />
        <SettingSelect label="Text size" value={settings.textSize} options={[{ label: 'Standard', value: 'Standard' }, { label: 'Large', value: 'Large' }]} onChange={v => update('textSize', v as 'Standard' | 'Large')} />
      </SettingSection>
      <SettingSection title="PRIVACY">
        <SettingToggle label="Face recognition consent" checked={settings.faceConsent} onChange={v => update('faceConsent', v)} />
        <div className="permission-row"><span>Camera permission</span><small>{navigator.mediaDevices ? 'Managed by browser' : 'Unavailable'}</small></div>
        <div className="permission-row"><span>Microphone permission</span><small>{navigator.mediaDevices ? 'Managed by browser' : 'Unavailable'}</small></div>
        <button className="danger-link" onClick={clearData}>Clear application data</button>
      </SettingSection>
      <SettingSection title="GENERAL">
        <div className="permission-row">
          <span>Platform mode</span>
          <small>{isNativeAndroidApp() ? 'Android App' : installedApp ? 'Installed App' : 'Web Browser'}</small>
        </div>
        {installEvent && !installedApp && (
          <div className="server-config">
            <button type="button" className="primary-button full" onClick={() => { void triggerInstall() }}>Install App on Device</button>
          </div>
        )}
        <div className="server-config">
          <label htmlFor="backend-url-input">Backend Server URL (PC USB / Wi-Fi)</label>
          <div className="add-contact">
            <input id="backend-url-input" value={serverUrl} onChange={e => setServerUrl(e.target.value)} placeholder="http://127.0.0.1:8000" aria-label="Backend server URL" />
            <button type="button" onClick={() => { void saveServer() }}>Test</button>
          </div>
          {serverNotice && <small>{serverNotice}</small>}
        </div>
        <div className="permission-row"><span>About AI Smart Vision</span><small>Version 1.0.0</small></div>
      </SettingSection>
    </AppLayout>
  )
}

function SettingSection({ title, children }: { title: string; children: ReactNode }) { return <section className="setting-section"><h2>{title}</h2><GlassCard className="settings-card">{children}</GlassCard></section> }
function SettingToggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) { return <label className="setting-row"><span>{label}</span><input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} /><i /></label> }
function SettingRange({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) { return <label className="setting-range"><span>{label}</span><input type="range" min="0" max="100" value={value} onChange={e => onChange(Number(e.target.value))} /></label> }
function SettingSelect({ label, value, options, onChange }: { label: string; value: string; options: Array<{ label: string; value: string }>; onChange: (v: string) => void }) { return <label className="setting-select"><span>{label}</span><select value={value} onChange={e => onChange(e.target.value)}>{options.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}</select></label> }

function NotFound() { return <Navigate to="/home" replace /> }

function AppRoutes() {
  const location = useLocation()
  useEffect(() => {
    applyAccessibilitySettings(loadSettings())
  }, [location.pathname])
  const publicRoutes = ['/', '/login', '/register']
  const hasToken = Boolean(getToken())
  if (!hasToken && !publicRoutes.includes(location.pathname)) {
    return <Navigate to="/login" replace />
  }
  return (
    <>
      <GlobalVoiceAssistant hasToken={hasToken} />
      <AnimatePresence mode="wait">
        <motion.div key={location.pathname} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}>
          <Routes location={location}>
            <Route path="/" element={<Splash />} />
            <Route path="/login" element={<AuthPage key="login" />} />
            <Route path="/register" element={<AuthPage key="register" registerMode />} />
            <Route path="/onboarding" element={<Onboarding />} />
            <Route path="/home" element={<HomePage />} />
            <Route path="/scan" element={<ScanPage />} />
            <Route path="/scan/objects" element={<ObjectPage />} />
            <Route path="/scan/currency" element={<CurrencyPage />} />
            <Route path="/scan/text" element={<TextPage />} />
            <Route path="/scan/faces" element={<FacePage />} />
            <Route path="/navigation" element={<NavigationPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </motion.div>
      </AnimatePresence>
    </>
  )
}

export default function App() {
  return <BrowserRouter><AppRoutes /></BrowserRouter>
}
