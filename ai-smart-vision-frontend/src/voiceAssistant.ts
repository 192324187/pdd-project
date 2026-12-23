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

export type AuthVoiceFields = {
  name?: string
  email?: string
  password?: string
  useSavedEmail?: boolean
  submit?: boolean
  clear?: boolean
  guided?: boolean
  forgot?: boolean
}

export type VoiceParseOptions = {
  pathname?: string
  hasToken?: boolean
  authPromptField?: 'name' | 'email' | 'password' | null
}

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
  | { type: 'auth'; mode: 'register' | 'login' | 'fill' | 'submit' | 'forgot-password' | 'get-started' | 'logout'; fields?: AuthVoiceFields; spoken: string }
  | { type: 'language'; lang: string; label: string }
  | { type: 'setting'; key: 'voice' | 'contrast' | 'motion' | 'faceConsent' | 'textSize' | 'speed' | 'ownerKeyword'; value?: boolean; textSize?: 'Standard' | 'Large'; speedDelta?: number; keyword?: string; spoken: string }
  | { type: 'history'; action: 'filter' | 'read' | 'clear'; filter?: string; spoken: string }
  | { type: 'onboarding'; action: 'next' | 'skip' }
  | { type: 'navigate-back' }
  | { type: 'page-action'; action: 'scan' | 'stop' | 'repeat' | 'mute' }
  | { type: 'help' }
  | { type: 'ignore' }

export type VoicePageActionDetail = {
  action:
    | 'scan'
    | 'stop'
    | 'repeat'
    | 'voice-enroll'
    | 'gemini-ask'
    | 'auth-fill'
    | 'auth-submit'
    | 'auth-forgot'
    | 'history-filter'
    | 'history-clear'
    | 'history-read'
    | 'onboarding-next'
    | 'onboarding-skip'
    | 'scan-mode'
    | 'profile-name'
  name?: string
  query?: string
  fields?: AuthVoiceFields
  filter?: string
  mode?: 'objects' | 'currency'
}

const VOICE_ACTION_EVENT = 'smartvision:voice-action'
const TTS_STATE_EVENT = 'smartvision:tts-state'
const MIC_LOCK_EVENT = 'smartvision:mic-lock'

const WAKE_WORD_REGEX = /^(?:hey|hi|ok|okay|hello|a)?\s*(?:vision|version|vission|mission|division)\b[\s,.:!?-]*/i
const WAKE_ANYWHERE_REGEX = /\b(?:hey|hi|ok|okay|hello)\s+(?:vision|version|vission|mission|division)\b[\s,.:!?-]*(.*)$/i

const SPOKEN_DIGITS: Record<string, string> = {
  zero: '0',
  oh: '0',
  one: '1',
  two: '2',
  three: '3',
  four: '4',
  five: '5',
  six: '6',
  seven: '7',
  eight: '8',
  nine: '9',
}

const LANGUAGE_MATCHERS: Array<{ pattern: RegExp; lang: string; label: string }> = [
  { pattern: /\b(english)\b/i, lang: 'en', label: 'English' },
  { pattern: /\b(telugu)\b/i, lang: 'te', label: 'Telugu' },
  { pattern: /\b(hindi)\b/i, lang: 'hi', label: 'Hindi' },
  { pattern: /\b(malayalam|malayam)\b/i, lang: 'ml', label: 'Malayalam' },
  { pattern: /\b(tamil)\b/i, lang: 'ta', label: 'Tamil' },
  { pattern: /\b(kannada)\b/i, lang: 'kn', label: 'Kannada' },
]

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

export function normalizeSpokenEmail(raw: string): string {
  const cleaned = raw
    .replace(/[.,!?;:'"]+$/g, '')
    .replace(/\b(zero|one|two|three|four|five|six|seven|eight|nine)\b/gi, word => SPOKEN_DIGITS[word.toLowerCase()] || word)
    .replace(/\s+at\s+the\s+rate\s+(?:of\s+)?/gi, '@')
    .replace(/\s+at\s+rate\s+/gi, '@')
    .replace(/\s+at\s+/gi, '@')
    .replace(/\s+dot\s+/gi, '.')
    .replace(/\s+underscore\s+/gi, '_')
    .replace(/\s+(?:dash|hyphen)\s+/gi, '-')
    .replace(/\s+plus\s+/gi, '+')
    .replace(/\s+/g, '')
    .trim()
    .toLowerCase()
  return cleaned
}

export function normalizeSpokenPassword(raw: string): string {
  return raw
    .replace(/[.,!?;:'"]+$/g, '')
    .replace(/\b(zero|oh|one|two|three|four|five|six|seven|eight|nine)\b/gi, word => SPOKEN_DIGITS[word.toLowerCase()] || word)
    .replace(/\s+at\s+(?:the\s+rate|sign)\s+/gi, '@')
    .replace(/\s+dot\s+/gi, '.')
    .replace(/\s+underscore\s+/gi, '_')
    .replace(/\s+(?:dash|hyphen)\s+/gi, '-')
    .replace(/\s+hash\s+/gi, '#')
    .replace(/\s+star\s+/gi, '*')
    .replace(/\s+/g, '')
    .trim()
}

export function extractAuthFields(raw: string): AuthVoiceFields {
  const fields: AuthVoiceFields = {}
  const trimmed = raw.trim()
  if (!trimmed) return fields

  const nameMatch = trimmed.match(
    /(?:display\s+name|full\s+name|my\s+name\s+is|name\s+is|user\s*name\s+is|username\s+is|user\s*name|username|name|as|named|for)\s+(.+?)(?=\s+(?:with\s+)?(?:my\s+)?(?:email|e-mail|mail|password|passcode|pass|and\s+email|and\s+password|submit|register|create|sign\s+in|login|$)|$)/i,
  )
  if (nameMatch?.[1]) {
    const cleanedName = cleanSpokenPersonName(nameMatch[1])
      .replace(/\b(?:With|And|Account|Profile|Please)\b$/gi, '')
      .trim()
    if (cleanedName && !cleanedName.includes('@') && !/^\d+$/.test(cleanedName) && !/^(?:is|account|new|now|please|me)$/i.test(cleanedName)) {
      fields.name = cleanedName
    }
  }

  const emailMatch = trimmed.match(
    /(?:my\s+email(?:\s+id|\s+address)?\s+is|email(?:\s+id|\s+address)?\s+is|e-mail\s+is|email|e-mail|mail)\s+(.+?)(?=\s+(?:and\s+)?(?:with\s+)?(?:my\s+)?(?:password|passcode|pass|display\s+name|username|name|submit|now|create|register|sign\s+in|login|$)|$)/i,
  )
  if (emailMatch?.[1]) {
    const candidate = normalizeSpokenEmail(emailMatch[1])
    if (candidate.includes('@')) fields.email = candidate
  } else {
    const inlineEmail = trimmed.match(/([a-z0-9._%+-]+\s*(?:@|\bat\b)\s*[a-z0-9.-]+\s*(?:\.|\bdot\b)\s*[a-z]{2,}(?:\s*(?:\.|\bdot\b)\s*[a-z]{2,})?)/i)
    if (inlineEmail?.[1]) {
      const candidate = normalizeSpokenEmail(inlineEmail[1])
      if (candidate.includes('@')) fields.email = candidate
    }
  }

  const passwordMatch = trimmed.match(
    /(?:my\s+password\s+is|password\s+is|passcode\s+is|pass\s+is|password|passcode)\s+(.+?)(?=\s+(?:and\s+)?(?:email|e-mail|name|username|submit|create\s+account|register\s+now|sign\s+in\s+now|login\s+now|$)|$)/i,
  )
  if (passwordMatch?.[1]) {
    const candidate = normalizeSpokenPassword(passwordMatch[1])
    if (candidate) fields.password = candidate
  }

  if (!fields.email && /\b(?:saved\s+email|last\s+email|previous\s+email|remembered\s+email|same\s+email)\b/i.test(trimmed)) {
    fields.useSavedEmail = true
  }

  if (/\b(?:submit|go\s+ahead|confirm|finish|create\s+(?:it|now|account\s+now)|register\s+now|sign\s+in\s+now|login\s+now|log\s+in\s+now|sign\s+me\s+in|log\s+me\s+in)\b/i.test(trimmed)) {
    fields.submit = true
  }

  if (/\b(?:clear\s+form|start\s+over|reset\s+form)\b/i.test(trimmed)) {
    fields.clear = true
  }

  return fields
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

export function parseVoiceCommand(
  transcript: string,
  awake: boolean,
  ownerKeyword = '',
  options: VoiceParseOptions = {},
): VoiceCommandIntent {
  const rawTrimmed = transcript.trim()
  const pathname = options.pathname || ''
  const onAuthScreen = pathname === '/' || pathname === '/login' || pathname === '/register'
  const promptField = onAuthScreen ? options.authPromptField || null : null
  const explicitGreetingWake = /^(?:hey|hi|ok|okay|hello)\s+(?:vision|version|vission|mission|division)\b/i.test(rawTrimmed)

  if (
    promptField &&
    rawTrimmed &&
    !explicitGreetingWake &&
    !/\b(stop|cancel|go\s+back|help|what\s+can\s+(?:you|i)\s+do|create\s+account|sign\s*in|sign\s*up|log\s*in|login|register|forgot\s+password|clear\s+form|start\s+over)\b/i.test(rawTrimmed)
  ) {
    const explicitFields = extractAuthFields(rawTrimmed)
    if (explicitFields.name || explicitFields.email || explicitFields.password || explicitFields.useSavedEmail) {
      return { type: 'auth', mode: 'fill', fields: explicitFields, spoken: 'Details updated.' }
    }
    const fields: AuthVoiceFields = {}
    if (promptField === 'name') fields.name = cleanSpokenPersonName(rawTrimmed) || rawTrimmed
    if (promptField === 'email') fields.email = normalizeSpokenEmail(rawTrimmed)
    if (promptField === 'password') fields.password = normalizeSpokenPassword(rawTrimmed)
    return {
      type: 'auth',
      mode: 'fill',
      fields,
      spoken: `${promptField} captured.`,
    }
  }

  const { hasWake, command: rawCmd } = stripWakeWord(transcript)

  if (!hasWake && !awake && !promptField) {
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

  if (/\b(help|commands|what can you do|what can i do|what all can i say)\b/i.test(lower)) {
    return { type: 'help' }
  }

  if (/\b(mute voice|stop speaking|be quiet|silence)\b/i.test(lower)) {
    return { type: 'page-action', action: 'mute' }
  }

  // Logout / Sign out anywhere
  if (/\b(log\s*out|sign\s*out|exit\s+account)\b/i.test(lower)) {
    return { type: 'auth', mode: 'logout', spoken: 'Signing out.' }
  }

  // Forgot / Reset password
  if (/\b(forgot\s+password|reset\s+password)\b/i.test(lower)) {
    const fields = extractAuthFields(command)
    return { type: 'auth', mode: 'forgot-password', fields, spoken: 'Sending password reset email.' }
  }

  // Get started on splash
  if (/\b(get\s+started)\b/i.test(lower)) {
    return { type: 'auth', mode: 'get-started', spoken: 'Opening sign in.' }
  }

  // Explicit Create Account / Sign Up / Register Account
  const isFaceTarget = /\b(face|person|contact|someone)\b/i.test(lower) || pathname === '/scan/faces'
  if (
    /\b(create\s+(?:an\s+)?account|new\s+account|sign\s*up|register\s+account|open\s+register|go\s+to\s+register)\b/i.test(lower) ||
    (!isFaceTarget && /\bregister\b/i.test(lower))
  ) {
    const fields = extractAuthFields(command)
    return {
      type: 'auth',
      mode: 'register',
      fields,
      spoken: fields.name || fields.email || fields.password
        ? 'Opening Create Account and filling your details.'
        : 'Opening Create Account. Say your display name.',
    }
  }

  // Login / Sign in (with optional spoken email & password)
  if (/\b(sign\s*in|log\s*in|login|already\s+have\s+an?\s+account)\b/i.test(lower)) {
    const fields = extractAuthFields(command)
    return {
      type: 'auth',
      mode: 'login',
      fields,
      spoken: fields.email || fields.password || fields.useSavedEmail
        ? 'Signing in with your voice details.'
        : 'Opening Sign In. Say your email address.',
    }
  }

  // Direct field dictation while on Welcome/Login/Register (or explicit field phrases like "my email is ...")
  if (
    onAuthScreen ||
    /\b(my\s+(?:name|email|password)\s+is|set\s+(?:name|email|password)|use\s+(?:saved|last)\s+email)\b/i.test(lower)
  ) {
    if (
      /\b(name|username|email|e-mail|mail|password|passcode|saved\s+email|last\s+email|submit|confirm|clear\s+form|start\s+over)\b/i.test(lower) &&
      !isFaceTarget &&
      !/\b(ask\s+gemini|search\s+in\s+gemini|currency|object|navigation|history|settings)\b/i.test(lower)
    ) {
      const fields = extractAuthFields(command)
      if (fields.name || fields.email || fields.password || fields.useSavedEmail || fields.submit || fields.clear) {
        return {
          type: 'auth',
          mode: fields.submit && !fields.name && !fields.email && !fields.password ? 'submit' : 'fill',
          fields,
          spoken: fields.clear
            ? 'Form cleared.'
            : fields.submit
              ? 'Submitting your details.'
              : 'Details updated.',
        }
      }
    }

    // Direct answer to a guided auth field prompt ("Ravi", "ravi at gmail dot com", "vision 1 2 3 4")
    if (
      promptField &&
      !hasWake &&
      !/\b(stop|cancel|back|help|login|register|create\s+account|sign\s+in|sign\s+up|currency|object|face|navigation)\b/i.test(lower)
    ) {
      const fields: AuthVoiceFields = {}
      if (promptField === 'name') fields.name = cleanSpokenPersonName(command) || command.trim()
      if (promptField === 'email') fields.email = normalizeSpokenEmail(command)
      if (promptField === 'password') fields.password = normalizeSpokenPassword(command)
      return {
        type: 'auth',
        mode: 'fill',
        fields,
        spoken: `${promptField} captured.`,
      }
    }
  }

  // Language switching from anywhere in the app
  if (/\b(language|speak\s+in|switch\s+to|change\s+to|translate\s+to)\b/i.test(lower)) {
    const matchedLang = LANGUAGE_MATCHERS.find(entry => entry.pattern.test(lower))
    if (matchedLang) {
      return { type: 'language', lang: matchedLang.lang, label: matchedLang.label }
    }
  }

  // Accessibility & Voice settings control by voice
  const keywordSetMatch = command.match(/(?:set|change)\s+(?:my\s+)?(?:voice\s+)?(?:keyword|passphrase|wake\s+word)\s+(?:to\s+)?(.+)/i)
  if (keywordSetMatch?.[1]) {
    const kw = keywordSetMatch[1].replace(/[.,!?;:'"]+$/g, '').trim()
    return { type: 'setting', key: 'ownerKeyword', keyword: kw, spoken: `Voice lock keyword set to ${kw}.` }
  }
  if (/\b(clear|remove|reset)\s+(?:my\s+)?(?:voice\s+)?(?:keyword|passphrase|wake\s+word)\b/i.test(lower)) {
    return { type: 'setting', key: 'ownerKeyword', keyword: '', spoken: 'Voice lock keyword cleared.' }
  }
  if (/\b(high\s+contrast|contrast)\b/i.test(lower)) {
    const off = /\b(off|disable|turn\s+off|normal)\b/i.test(lower)
    return { type: 'setting', key: 'contrast', value: !off, spoken: off ? 'High contrast disabled.' : 'High contrast enabled.' }
  }
  if (/\b(reduce\s+motion|motion)\b/i.test(lower)) {
    const off = /\b(off|disable|turn\s+off)\b/i.test(lower)
    return { type: 'setting', key: 'motion', value: !off, spoken: off ? 'Reduce motion disabled.' : 'Reduce motion enabled.' }
  }
  if (/\b(large\s+text|big\s+text|bigger\s+text)\b/i.test(lower)) {
    return { type: 'setting', key: 'textSize', textSize: 'Large', spoken: 'Text size set to large.' }
  }
  if (/\b(standard\s+text|normal\s+text|small\s+text)\b/i.test(lower)) {
    return { type: 'setting', key: 'textSize', textSize: 'Standard', spoken: 'Text size set to standard.' }
  }
  if (/\b(speak\s+faster|faster\s+voice|increase\s+speed)\b/i.test(lower)) {
    return { type: 'setting', key: 'speed', speedDelta: 15, spoken: 'Speech speed increased.' }
  }
  if (/\b(speak\s+slower|slower\s+voice|decrease\s+speed)\b/i.test(lower)) {
    return { type: 'setting', key: 'speed', speedDelta: -15, spoken: 'Speech speed decreased.' }
  }
  if (/\b(face\s+consent)\b/i.test(lower)) {
    const off = /\b(off|disable|turn\s+off)\b/i.test(lower)
    return { type: 'setting', key: 'faceConsent', value: !off, spoken: off ? 'Face consent disabled.' : 'Face recognition consent enabled.' }
  }

  // Onboarding controls
  if (pathname === '/onboarding') {
    if (/\b(skip|finish|done)\b/i.test(lower)) {
      return { type: 'onboarding', action: 'skip' }
    }
    if (/\b(next|continue)\b/i.test(lower)) {
      return { type: 'onboarding', action: 'next' }
    }
  }

  // History actions
  if (/\b(clear\s+history|delete\s+history)\b/i.test(lower)) {
    return { type: 'history', action: 'clear', spoken: 'Clearing scan history.' }
  }
  if (/\b(read\s+history|tell\s+history)\b/i.test(lower)) {
    return { type: 'history', action: 'read', spoken: 'Reading recent scans.' }
  }
  const historyFilterMatch = command.match(/(?:filter|show)\s+(all|object|objects|currency|text|face|faces|navigation)\s*(?:history|scans)?/i)
  if (historyFilterMatch?.[1]) {
    const rawF = historyFilterMatch[1].toLowerCase()
    const mapped =
      rawF.startsWith('object') ? 'Object' :
      rawF === 'currency' ? 'Currency' :
      rawF === 'text' ? 'Text' :
      rawF.startsWith('face') ? 'Face' :
      rawF === 'navigation' ? 'Navigation' :
      'All'
    return { type: 'history', action: 'filter', filter: mapped, spoken: `Showing ${mapped} history.` }
  }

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

  if (/\b(go\s+back|previous\s+screen|previous\s+page)\b/i.test(lower) || normalized.toLowerCase() === 'back') {
    return { type: 'navigate-back' }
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

  if (/\b(face|faces|facial|who is|expression|emotion|recognize person|recognition person|face regin\w*)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan/faces?autostart=1',
      spoken: 'Opening face recognition and starting live camera scan.',
      enableFaceConsent: true,
    }
  }

  if (/\b(navigat\w*|nagivat\w*|walk|walking|path|way|direction|guide|guidance|obstacle|obstacles)\b/i.test(lower)) {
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

  if (/\b(scanner|scan\s+menu|vision\s+scanner)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/scan',
      spoken: 'Opening AI vision scanner.',
    }
  }

  if (/\b(scan now|scan again|check again|capture|take photo|start camera|scan)\b/i.test(lower)) {
    return { type: 'page-action', action: 'scan' }
  }

  if (/\b(history|recent|past scans)\b/i.test(lower)) {
    return {
      type: 'route',
      path: '/history?autostart=1',
      spoken: 'Opening scan history.',
    }
  }

  if (/\b(profile|my account|edit profile)\b/i.test(lower)) {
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
