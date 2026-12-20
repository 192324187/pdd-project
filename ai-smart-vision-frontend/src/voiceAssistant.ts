export type SpeechRecognitionAlternativeLike = {
  transcript: string
  confidence?: number
}

export type SpeechRecognitionResultLike = {
  isFinal?: boolean
  0: SpeechRecognitionAlternativeLike
  length: number
}

export type SpeechRecognitionEventLike = {
  resultIndex?: number
  results: ArrayLike<SpeechRecognitionResultLike>
}

export type SpeechRecognitionErrorEventLike = {
  error?: string
}

export type SpeechRecognitionLike = {
  lang: string
  continuous?: boolean
  interimResults?: boolean
  maxAlternatives?: number
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: ((event?: SpeechRecognitionErrorEventLike) => void) | null
  onend?: (() => void) | null
  start: () => void
  stop: () => void
  abort?: () => void
}

export type SpeechRecognitionConstructor = new () => SpeechRecognitionLike

export type VoiceRouteIntent = {
  type: 'route'
  path: string
  spoken: string
  enableFaceConsent?: boolean
}

export type VoiceCommandIntent =
  | { type: 'wake' }
  | VoiceRouteIntent
  | { type: 'enroll-face'; name: string }
  | { type: 'enroll-face-prompt' }
  | { type: 'gemini-ask'; query: string }
  | { type: 'page-action'; action: 'scan' | 'stop' | 'repeat' }
  | { type: 'help' }
  | { type: 'ignore' }

export type VoicePageActionDetail = {
  action: 'scan' | 'stop' | 'repeat' | 'voice-enroll' | 'gemini-ask'
  name?: string
  query?: string
}

const VOICE_ACTION_EVENT = 'smartvision:voice-action'
const TTS_STATE_EVENT = 'smartvision:tts-state'
const MIC_LOCK_EVENT = 'smartvision:mic-lock'

const WAKE_WORD_REGEX = /^(?:hey|hi|ok|okay|hello|a)?\s*(?:vision|version|vission|mission|division)\b[\s,.:!?-]*/i
const WAKE_ANYWHERE_REGEX = /\b(?:hey|hi|ok|okay|hello)\s+(?:vision|version|vission|mission|division)\b[\s,.:!?-]*(.*)$/i

export function getSpeechRecognitionCtor(): SpeechRecognitionConstructor | null {
  const speechWindow = window as Window & {
    SpeechRecognition?: SpeechRecognitionConstructor
    webkitSpeechRecognition?: SpeechRecognitionConstructor
  }
  return speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition || null
}

export function cleanSpokenPersonName(raw: string): string {
  const cleaned = raw
    .replace(WAKE_WORD_REGEX, '')
    .replace(/^(?:enroll|register|save|add)\s*/i, '')
    .replace(/^(?:this\s+)?(?:person|face|contact|name|his|her|their)\s*/i, '')
    .replace(/^(?:name\s+is|as|named|for|to)\s+/i, '')
    .replace(/[.,!?;:'"]+$/g, '')
    .trim()
  if (!cleaned) return ''
  return cleaned
    .split(/\s+/)
    .slice(0, 4)
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

export function isTtsEcho(transcript: string, lastSpoken: string): boolean {
  const heardWords = transcript.toLowerCase().replace(/[^a-z0-9\s]/g, '').split(/\s+/).filter(w => w.length >= 2)
  const spokenSet = new Set(lastSpoken.toLowerCase().replace(/[^a-z0-9\s]/g, '').split(/\s+/).filter(w => w.length >= 2))
  if (!heardWords.length || !spokenSet.size) return false
  const overlap = heardWords.filter(w => spokenSet.has(w)).length
  return overlap / heardWords.length >= 0.65 && heardWords.length >= 3
}

export function stripWakeWord(transcript: string): { hasWake: boolean; command: string } {
  const trimmed = transcript.trim()
  if (!trimmed) return { hasWake: false, command: '' }

  if (WAKE_WORD_REGEX.test(trimmed)) {
    return {
      hasWake: true,
      command: trimmed.replace(WAKE_WORD_REGEX, '').trim(),
    }
  }

  const embedded = trimmed.match(WAKE_ANYWHERE_REGEX)
  if (embedded) {
    return {
      hasWake: true,
      command: (embedded[1] || '').trim(),
    }
  }

  return { hasWake: false, command: trimmed }
}

export function parseVoiceCommand(transcript: string, awake: boolean, ownerKeyword = ''): VoiceCommandIntent {
  const { hasWake, command: rawCmd } = stripWakeWord(transcript)
  if (!hasWake && !awake) {
    return { type: 'ignore' }
  }

  let command = rawCmd
  const pass = ownerKeyword.trim().toLowerCase()
  if (pass) {
    const passRegex = new RegExp(`^${pass.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b[\\s,.:!?-]*`, 'i')
    if (hasWake && !passRegex.test(command)) {
      return { type: 'ignore' }
    }
    command = command.replace(passRegex, '').trim()
  }

  if (hasWake && !command) {
    return { type: 'wake' }
  }

  const normalized = command
    .replace(/^(?:please|can you|could you|go to|navigate to|take me to|switch to|open|start|launch|show|check|turn on)\s+/i, '')
    .trim()
  const lower = command.toLowerCase()

  // Direct Gemini Q&A search ("search in gemini ...", "ask gemini ...", "tell me about ...")
  const geminiMatch = command.match(
    /^(?:(?:please|can you|could you)\s+)?(?:search\s+in\s+gemini|ask\s+gemini|search\s+gemini|gemini\s+search|gemini|find\s+answer(?:\s+for|\s+about)?|tell\s+me\s+about|explain|search(?:\s+for)?)\s+(.+)$/i,
  )
  if (geminiMatch && geminiMatch[1]?.trim()) {
    return { type: 'gemini-ask', query: geminiMatch[1].trim() }
  }
  if (/\b(?:in\s+gemini|from\s+gemini|with\s+gemini|ask\s+gemini|search\s+gemini)\b/i.test(lower)) {
    const stripped = command.replace(/\b(?:search|ask|in|from|with|gemini)\b/gi, ' ').replace(/\s+/g, ' ').trim()
    return { type: 'gemini-ask', query: stripped || command }
  }

  // Face enrollment must match before general "face" routing.
  if (/\b(?:enroll|register|save face|add face|add contact|add person|new face)\b/i.test(lower)) {
    const candidate = cleanSpokenPersonName(command)
    const genericWords = new Set(['face', 'person', 'contact', 'name', 'someone', 'this', 'me', 'recognition', 'regination'])
    if (candidate && !genericWords.has(candidate.toLowerCase())) {
      return { type: 'enroll-face', name: candidate }
    }
    return { type: 'enroll-face-prompt' }
  }

  if (/\b(stop|cancel|quiet|mute|pause)\b/i.test(lower)) {
    return { type: 'page-action', action: 'stop' }
  }

  if (/\b(repeat|say again|speak again|again)\b/i.test(lower) && !/\b(scan|read)\b/i.test(lower)) {
    return { type: 'page-action', action: 'repeat' }
  }

  if (/\b(currency|money|rupee|rupees|dollar|dollars|euro|euros|cash|banknote|bank note|note|notes|paisa|denomination)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan/currency?autostart=1',
      spoken: 'Opening currency recognition and starting camera scan.',
    }
  }

  if (/\b(face|faces|facial|who is|recognize person|recognition person)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan/faces?autostart=1',
      spoken: 'Opening face recognition and starting live camera scan.',
      enableFaceConsent: true,
    }
  }

  if (/\b(navigat\w*|walk|walking|path|way|direction|guide|guidance|obstacle|obstacles)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/navigation?autostart=1',
      spoken: 'Opening navigation assistance and starting live guidance.',
    }
  }

  if (/\b(text|ocr|document|paper|book|sign|label|letter|read this|read text|read aloud)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan/text?autostart=1',
      spoken: 'Opening text reading and starting camera.',
    }
  }

  if (/\b(object|objects|thing|things|around me|what is this|what is in front|scene|describe|surroundings)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan/objects?autostart=1',
      spoken: 'Opening object recognition and starting camera scan.',
    }
  }

  if (/\b(scan now|scan again|check again|capture|take photo|scan)\b/i.test(lower)) {
    return { type: 'page-action', action: 'scan' }
  }

  if (/\b(history|recent|past scans)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/history?autostart=1',
      spoken: 'Opening scan history.',
    }
  }

  if (/\b(profile|account)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/profile',
      spoken: 'Opening profile.',
    }
  }

  if (/\b(home|main screen|main menu|dashboard)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/home',
      spoken: 'Home screen.',
    }
  }

  if (/\b(settings|preferences)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/settings',
      spoken: 'Opening settings.',
    }
  }

  if (/\b(assistant|chat)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/assistant',
      spoken: 'Opening voice assistant.',
    }
  }

  if (/\b(help|commands|what can you do)\b/i.test(lower)) {
    return { type: 'help' }
  }

  if (hasWake && normalized) {
    return {
      type: 'gemini-ask',
      query: normalized,
    }
  }

  return { type: 'ignore' }
}

export function dispatchVoiceAction(detail: VoicePageActionDetail) {
  window.dispatchEvent(new CustomEvent<VoicePageActionDetail>(VOICE_ACTION_EVENT, { detail }))
}

export function onVoiceAction(handler: (detail: VoicePageActionDetail) => void): () => void {
  const listener = (event: Event) => {
    const custom = event as CustomEvent<VoicePageActionDetail>
    if (custom.detail) handler(custom.detail)
  }
  window.addEventListener(VOICE_ACTION_EVENT, listener)
  return () => window.removeEventListener(VOICE_ACTION_EVENT, listener)
}

export function emitTtsState(speaking: boolean) {
  window.dispatchEvent(new CustomEvent<{ speaking: boolean }>(TTS_STATE_EVENT, { detail: { speaking } }))
}

export function onTtsState(handler: (speaking: boolean) => void): () => void {
  const listener = (event: Event) => {
    const custom = event as CustomEvent<{ speaking: boolean }>
    handler(Boolean(custom.detail?.speaking))
  }
  window.addEventListener(TTS_STATE_EVENT, listener)
  return () => window.removeEventListener(TTS_STATE_EVENT, listener)
}

export function emitMicLock(locked: boolean) {
  window.dispatchEvent(new CustomEvent<{ locked: boolean }>(MIC_LOCK_EVENT, { detail: { locked } }))
}

export function onMicLock(handler: (locked: boolean) => void): () => void {
  const listener = (event: Event) => {
    const custom = event as CustomEvent<{ locked: boolean }>
    handler(Boolean(custom.detail?.locked))
  }
  window.addEventListener(MIC_LOCK_EVENT, listener)
  return () => window.removeEventListener(MIC_LOCK_EVENT, listener)
}
