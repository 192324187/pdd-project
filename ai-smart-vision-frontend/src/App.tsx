import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowLeft, Bell, Camera, Check, ChevronRight, CircleUserRound, FileText,
  Compass, Copy, Eye, Smile, History, Home, Mic, MicOff,
  Pause, Play, RotateCcw, ScanLine, Search, Settings, ShieldCheck, Sparkles,
  Square, Trash2, Volume2, WalletCards, X,
} from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  BrowserRouter, NavLink, Navigate, Route, Routes, useLocation, useNavigate,
} from 'react-router-dom'
import { apiRequest, apiUpload, captureVisibleFrame, clearSession, getToken, getUserId, login, register, resetPassword } from './api'

type OrbState = 'idle' | 'listening' | 'processing' | 'scanning' | 'speaking' | 'success' | 'error'
type HistoryItem = { id: string; category: string; result: string; date: string; remote?: boolean }
type SpeechRecognitionEventLike = { results: ArrayLike<ArrayLike<{ transcript: string }>> }
type SpeechRecognitionLike = {
  lang: string
  onresult: (event: SpeechRecognitionEventLike) => void
  onerror: () => void
  start: () => void
  stop: () => void
}
type SpeechRecognitionConstructor = new () => SpeechRecognitionLike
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
let speechUnlocked = false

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

function speak(text: string, fallbackText?: string) {
  const settings = loadSettings()
  if (!settings.voice || !('speechSynthesis' in window) || !text.trim()) return
  const lang = settings.language || 'en'
  const matchedVoice = findVoiceForLanguage(lang)
  const spokenText = lang !== 'en' && !matchedVoice && fallbackText ? fallbackText : text
  const spokenLang = lang !== 'en' && !matchedVoice && fallbackText ? 'en-US' : (matchedVoice?.lang || lang)

  window.clearTimeout(speakTimer)
  const enqueue = () => {
    const utterance = new SpeechSynthesisUtterance(spokenText)
    activeUtterance = utterance
    utterance.volume = Math.max(0.1, Math.min(1, settings.volume / 100))
    utterance.rate = Math.max(0.5, Math.min(2, 0.5 + (settings.speed / 100) * 1.5))
    utterance.lang = spokenLang
    if (matchedVoice) utterance.voice = matchedVoice
    utterance.onend = () => {
      if (activeUtterance === utterance) activeUtterance = null
    }
    utterance.onerror = () => {
      if (activeUtterance === utterance) activeUtterance = null
    }
    window.speechSynthesis.resume()
    window.speechSynthesis.speak(utterance)
  }

  if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
    window.speechSynthesis.cancel()
    speakTimer = window.setTimeout(enqueue, 60)
  } else {
    enqueue()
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

function AppLayout({ children, title, back }: { children: ReactNode; title?: string; back?: boolean }) {
  return (
    <div className="app-shell">
      <Header title={title} back={back} />
      <main className="page-content">{children}</main>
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
        <p>Your intelligent vision companion for a more connected, confident world.</p>
        <button className="primary-button" onClick={() => navigate(getToken() ? '/onboarding' : '/login')}>Get Started <ChevronRight /></button>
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
  const Icon = slides[slide].icon
  return (
    <div className="onboarding">
      <button className="text-button skip" onClick={() => navigate('/home')}>Skip</button>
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

  const submit = async () => {
    if (registerMode && name.trim().length === 0) {
      setError('Please enter a display name.')
      return
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.')
      return
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (registerMode) await register(email, password, name)
      else await login(email, password)
      navigate('/onboarding')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.')
    } finally {
      setBusy(false)
    }
  }

  const handleReset = async () => {
    if (!email.trim() || !email.includes('@')) {
      setError('Enter your email address first to receive a password reset link.')
      return
    }
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const res = await resetPassword(email.trim())
      setNotice(res.message || 'Password reset email sent if the account exists.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Password reset request failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="onboarding auth-page">
      <button className="text-button skip" onClick={() => navigate('/')}>Back</button>
      <div className="onboarding-visual">
        <VisionOrb small />
        <h1>{registerMode ? 'Create Account' : 'Welcome Back'}</h1>
        <p>{registerMode ? 'Create your Smart Vision profile.' : 'Sign in to connect to your vision assistant.'}</p>
      </div>
      <form className="auth-form" onSubmit={e => { e.preventDefault(); void submit() }}>
        {registerMode && <input value={name} onChange={e => setName(e.target.value)} placeholder="Display name" aria-label="Display name" required />}
        <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email" aria-label="Email" required />
        <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password (minimum 8 characters)" aria-label="Password" minLength={8} required />
        {error && <div className="warning-banner">{error}</div>}
        {notice && <div className="privacy-banner">{notice}</div>}
        <button type="submit" className="primary-button" disabled={busy}>{busy ? 'Please wait...' : registerMode ? 'Create Account' : 'Sign In'} <ChevronRight /></button>
        {!registerMode && (
          <button type="button" className="text-button" onClick={() => { void handleReset() }} disabled={busy}>
            Forgot password?
          </button>
        )}
        <button type="button" className="text-button" onClick={() => { setError(''); setNotice(''); navigate(registerMode ? '/login' : '/register') }}>
          {registerMode ? 'Already have an account? Sign in' : 'New here? Create an account'}
        </button>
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

function CurrencyScanner({ compact = false }: { compact?: boolean }) {
  const [camera, setCamera] = useState(false)
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [orb, setOrb] = useState<OrbState>('idle')
  const [result, setResult] = useState<{ denomination: number | null; status: string; confidence: number | null; voice: string; fallback?: string } | null>(null)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
  useEffect(() => {
    if (!camera || !video) return
    let cancelled = false
    let timeout = 0
    const analyze = async () => {
      try {
        setOrb('processing')
        const image = await captureVisibleFrame(video, 800)
        const lang = encodeURIComponent(loadSettings().language || 'en')
        const response = await apiUpload<{ denomination: number | null; status: string; confidence: number | null }>(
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
        const key = `${data.status}:${data.denomination ?? 'none'}`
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
  const stopCamera = () => {
    setCamera(false)
    setVideo(null)
    lastSpoken.current = ''
  }
  return (
    <div className={compact ? 'currency-page compact' : 'currency-page'}>
      {!compact && <><span className="eyebrow">LIVE CURRENCY RECOGNITION</span><p className="page-lead">Show one Indian banknote to the camera. The detected denomination will be spoken aloud.</p></>}
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Live currency scan running' : 'Camera is off'}</span></div>
      <CameraPreview active={camera} label="Live currency detection camera" className="compact-preview" onVideoReady={setVideo} onCameraError={message => { setError(message); setVideo(null); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <GlassCard className="live-result">
        <VisionOrb state={orb} small />
        <div aria-live="polite"><span>DETECTED CURRENCY</span><strong>{result?.denomination ? `₹${result.denomination}` : (result?.status === 'Not Money' || result?.status === 'Unknown Currency') ? 'Not money' : 'Waiting for a banknote'}</strong>
          <small>{result ? result.voice : 'Tap Start Live Scan below to identify and hear the banknote.'}</small>
          {result?.confidence !== null && result?.confidence !== undefined && <small>Confidence: {Math.round(result.confidence * 100)}%</small>}
        </div>
        {result && <button className="speak-icon-btn" onClick={() => { unlockSpeech(); speak(result.voice, result.fallback) }} aria-label="Speak currency result"><Volume2 size={18} /></button>}
      </GlassCard>
      <button className={`primary-button full thumb-cta ${camera ? 'danger-button' : ''}`} aria-pressed={camera} onClick={() => { unlockSpeech(); if (camera) { stopCamera() } else { setError(''); setResult(null); setCamera(true) } }}>{camera ? <><Square /> Stop Scan</> : <><ScanLine /> Start Live Scan</>}</button>
    </div>
  )
}

function ScanPage() {
  const [mode, setMode] = useState<'objects' | 'currency'>('objects')
  const navigate = useNavigate()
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
  const [camera, setCamera] = useState(false)
  const [scanning, setScanning] = useState(false)
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [orb, setOrb] = useState<OrbState>('idle')
  const [detections, setDetections] = useState<Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number }>>([])
  const [hasAnalyzed, setHasAnalyzed] = useState(false)
  const [sceneDescription, setSceneDescription] = useState('')
  const [sceneFallback, setSceneFallback] = useState('')
  const [enhanced, setEnhanced] = useState(() => loadSettings().cloudSceneConsent)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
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
          objects?: Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number }>
          description?: string | null
        } | Array<{ name: string; position: string; confidence: number; box: number[]; width_px?: number; height_px?: number }>>(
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
            <strong>{item.name}</strong><span>{item.position}</span><small>{Math.round(item.confidence * 100)}% confidence{item.width_px && item.height_px ? ` · Image size ${item.width_px} × ${item.height_px} px` : ''}</small>
          </div>
        )) : <p>{scanning ? hasAnalyzed ? 'No objects were detected in the latest processed frame.' : 'Analyzing the camera image…' : 'Detected objects and their positions will appear here.'}</p>}
      </div>
      <p className="measurement-note">Pixel dimensions describe the image region, not real-world size. Physical measurement requires a known-size reference and camera calibration.</p>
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
  const [camera, setCamera] = useState(false)
  const [text, setText] = useState('')
  const [spokenVoice, setSpokenVoice] = useState('')
  const [spokenFallback, setSpokenFallback] = useState('')
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const capture = async () => {
    unlockSpeech()
    setError('')
    setBusy(true)
    try {
      const file = await captureVisibleFrame()
      const lang = encodeURIComponent(loadSettings().language || 'en')
      const response = await apiUpload<{ extracted_text: string }>(`/api/vision/read-text?lang=${lang}`, file)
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
      setError(err instanceof Error ? err.message : 'Text reading failed.')
    } finally {
      setBusy(false)
    }
  }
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
      <CameraPreview active={camera} label="Text reading preview" onCameraError={message => { setError(message); setCamera(false) }} />
      {error && <div className="warning-banner">{error}</div>}
      <div className="document-actions">
        <button className="secondary-button" aria-pressed={camera} onClick={() => { setError(''); setCamera(!camera) }}><Camera size={18} /> {camera ? 'Stop Camera' : 'Start Camera'}</button>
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
    </AppLayout>
  )
}

function FacePage() {
  const navigate = useNavigate()
  const [camera, setCamera] = useState(false)
  const [recognized, setRecognized] = useState(false)
  const [contact, setContact] = useState('')
  const [identity, setIdentity] = useState('')
  const [faceVoice, setFaceVoice] = useState('')
  const [faceFallback, setFaceFallback] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [consent, setConsent] = useState(false)
  const [contacts, setContacts] = useState<Array<{ face_id: string; display_name: string }>>([])
  const enrollInputRef = useRef<HTMLInputElement>(null)
  useEffect(() => {
    apiRequest<{ faces: Array<{ face_id: string; display_name: string }> }>('/api/vision/faces')
      .then(result => setContacts(result.faces || []))
      .catch(err => setError(err instanceof Error ? err.message : 'Unable to load enrolled contacts.'))
  }, [])
  const run = async () => {
    unlockSpeech()
    if (!loadSettings().faceConsent) {
      setError('Enable Face recognition consent in Settings before scanning faces.')
      return
    }
    setError('')
    setBusy(true)
    try {
      const file = await captureVisibleFrame()
      const response = await apiUpload<{ identity: string; status: string }>(
        '/api/vision/face-recognition',
        file,
        { consent_confirmed: loadSettings().faceConsent, lang: loadSettings().language || 'en' },
      )
      if (!response.success) throw new Error(apiErrorMessage(response, 'Face recognition failed.'))
      const name = response.data?.identity || 'Unknown Person'
      const spoken = response.voice_response || name
      setIdentity(name)
      setFaceVoice(spoken)
      setFaceFallback(response.speech_fallback || '')
      setRecognized(response.data?.status === 'Known Person')
      saveHistory('Face', name, response.history_id || undefined)
      if (response.history_id === '') setError('Cloud history is unavailable; this result remains on this device only.')
      speak(spoken, response.speech_fallback)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Face recognition failed.')
    } finally {
      setBusy(false)
    }
  }
  const enroll = async () => {
    if (!loadSettings().faceConsent) {
      setError('Enable Face recognition consent in Settings before enrolling faces.')
      return
    }
    if (!contact.trim()) {
      setError('Enter the person’s name before enrolling.')
      enrollInputRef.current?.focus()
      return
    }
    if (!consent) {
      setError('Confirm that this person consented before enrolling their face.')
      return
    }
    setError('')
    setBusy(true)
    try {
      const enrolledName = contact.trim()
      const file = await captureVisibleFrame()
      const response = await apiUpload<{ face_id?: string; display_name?: string }>(
        '/api/vision/enroll-face',
        file,
        {
          display_name: enrolledName,
          consent_confirmed: consent,
          recognition_consent: loadSettings().faceConsent,
        },
      )
      if (!response.success) throw new Error(apiErrorMessage(response, 'Face enrollment failed.'))
      const createdId = response.data?.face_id
      const createdName = response.data?.display_name || enrolledName
      setIdentity(createdName)
      setRecognized(true)
      setContact('')
      setConsent(false)
      if (createdId) {
        setContacts(prev => [...prev.filter(item => item.face_id !== createdId), { face_id: createdId, display_name: createdName }])
      }
      const updated = await apiRequest<{ faces: Array<{ face_id: string; display_name: string }> }>('/api/vision/faces')
      setContacts(updated.faces || [])
      speak(`${createdName} enrolled. Scan again to verify.`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Face enrollment failed.')
    } finally {
      setBusy(false)
    }
  }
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
      <div className="privacy-banner"><ShieldCheck /><span><strong>Private face matching</strong><small>Only your enrolled contacts are matched. Enroll a person only with their consent.</small></span></div>
      {!loadSettings().faceConsent && <div className="warning-banner">Face matching is off until you enable its consent setting. <button className="inline-clear" onClick={() => navigate('/settings')}>Open Settings</button></div>}
      <div className="scanner-toolbar"><span className="toolbar-status">{camera && <i className="live-dot" />}{camera ? 'Camera active' : 'FACE RECOGNITION · Camera off'}</span></div>
      <CameraPreview active={camera} label="Face recognition preview" onCameraError={message => { setError(message); setCamera(false) }} />
      <div className="face-frame"><div /><span>{recognized ? 'MATCH FOUND' : 'FACE SCANNING FRAME'}</span></div>
      {error && <div className="warning-banner">{error}</div>}
      <div className="document-actions">
        <button className="secondary-button" aria-pressed={camera} onClick={() => { setError(''); setCamera(!camera) }}><Camera size={18} /> {camera ? 'Stop Camera' : 'Start Camera'}</button>
        <button className="primary-button" onClick={() => { void run() }} disabled={busy}><ScanLine /> {busy ? 'Scanning...' : 'Recognize Face'}</button>
      </div>
      <GlassCard className="face-result">
        <div aria-live="polite">
          <strong>{recognized ? identity : identity || 'No recognized contact yet'}</strong>
          <small>{faceVoice || (recognized ? 'Matched against your enrolled contacts' : identity === 'Unknown Person' ? 'Not in your enrolled contacts yet — enter their name below and tap Enroll.' : 'Recognition results are based on your saved face profiles.')}</small>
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
        <div className="add-contact"><input ref={enrollInputRef} value={contact} onChange={e => setContact(e.target.value)} onKeyDown={e => e.key === 'Enter' && void enroll()} placeholder="Person's name" aria-label="Person's name" /><button onClick={() => { void enroll() }} disabled={busy}>{busy ? 'Saving...' : 'Enroll'}</button></div>
        <label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I confirm this person has agreed to face enrollment.</label>
      </GlassCard>
    </AppLayout>
  )
}

function NavigationPage() {
  const [active, setActive] = useState(false)
  const [video, setVideo] = useState<HTMLVideoElement | null>(null)
  const [camera, setCamera] = useState(false)
  const [direction, setDirection] = useState('Start guidance to analyze the camera view.')
  const [navFallback, setNavFallback] = useState('')
  const [details, setDetails] = useState<{ left_obstacles: number; center_obstacles: number; right_obstacles: number } | null>(null)
  const [error, setError] = useState('')
  const lastSpoken = useRef('')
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
        const image = await captureVisibleFrame(video, 800)
        const lang = encodeURIComponent(loadSettings().language || 'en')
        const response = await apiUpload<{ direction: string; guidance: string; left_obstacles: number; center_obstacles: number; right_obstacles: number }>(
          `/api/vision/navigation?lang=${lang}`,
          image,
        )
        if (cancelled) return
        if (!response.success || !response.data) throw new Error(apiErrorMessage(response, 'Navigation analysis failed.'))
        const guidance = response.data.guidance || response.voice_response || 'No guidance was returned.'
        const fallback = response.speech_fallback || ''
        setDirection(guidance)
        setNavFallback(fallback)
        setDetails(response.data)
        if (guidance !== lastSpoken.current) {
          lastSpoken.current = guidance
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
      if (!cancelled) timeout = window.setTimeout(analyze, 2500)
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
  const toggleVoice = () => {
    if (state === 'listening') {
      recognitionRef.current?.stop()
      recognitionRef.current = null
      setState('idle')
      return
    }
    const speechWindow = window as Window & {
      SpeechRecognition?: SpeechRecognitionConstructor
      webkitSpeechRecognition?: SpeechRecognitionConstructor
    }
    const SpeechRec = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition
    if (!SpeechRec) {
      setResponse('Voice input is not supported by this browser. Type your question instead.')
      setState('error')
      return
    }
    try {
      const recognition = new SpeechRec()
      recognitionRef.current = recognition
      recognition.lang = loadSettings().language || 'en'
      recognition.onresult = event => {
        const transcript = event.results[0]?.[0]?.transcript
        recognitionRef.current = null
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
        setResponse('Voice input failed. Check microphone permission or type your question.')
        setState('error')
      }
      setState('listening')
      recognition.start()
    } catch (err) {
      recognitionRef.current = null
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
      setItems([...local, ...mapped.filter(item => !local.some(saved => saved.id === item.id))])
    }).catch(err => {
      setHistoryError(err instanceof Error ? `Cloud history unavailable: ${err.message}` : 'Cloud history is unavailable.')
    })
  }, [])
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
  const saveProfile = async () => {
    if (!name.trim()) {
      setError('Display name cannot be empty.')
      return
    }
    setError('')
    try {
      if (getToken()) await apiRequest('/api/auth/profile', { method: 'PUT', body: JSON.stringify({ display_name: name.trim() }) })
      localStorage.setItem('smartVisionName', name.trim())
      setName(name.trim())
      setEditing(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save profile.')
    }
  }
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

function SettingsPage() {
  const navigate = useNavigate()
  const [settings, setSettings] = useState<AppSettings>(loadSettings)
  const [error, setError] = useState('')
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
      <SettingSection title="GENERAL"><div className="permission-row"><span>About AI Smart Vision</span><small>Version 1.0.0</small></div></SettingSection>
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
  if (!getToken() && !publicRoutes.includes(location.pathname)) {
    return <Navigate to="/login" replace />
  }
  return (
    <AnimatePresence mode="wait">
      <motion.div key={location.pathname} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}>
        <Routes location={location}>
          <Route path="/" element={<Splash />} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/register" element={<AuthPage registerMode />} />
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
  )
}

export default function App() {
  return <BrowserRouter><AppRoutes /></BrowserRouter>
}
