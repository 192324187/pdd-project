const DURATION = 10

const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v)
const ease = (t, a, b) => {
  const u = clamp((t - a) / (b - a), 0, 1)
  return u * u * u * (10 + u * (-15 + 6 * u))
}
const mix = (a, b, k) => a + (b - a) * k
const fmt = n => Number(n.toFixed(3))

function irisPaths(ringColor, bracketColor, pupilColor, bracketSpread = 0, pupilScale = 1) {
  const bx = fmt(bracketSpread)
  const ps = fmt(pupilScale)
  return [
    `<path fill-rule="evenodd" fill="${ringColor}" d="M-50 0C-36 -30 -19 -41 0 -41C19 -41 36 -30 50 0C36 30 19 41 0 41C-19 41 -36 30 -50 0ZM-32.5 0C-22.5 16.5 -11.5 24 0 24C11.5 24 22.5 16.5 32.5 0C22.5 -16.5 11.5 -24 0 -24C-11.5 -24 -22.5 -16.5 -32.5 0Z"/>`,
    `<g transform="translate(${-bx} 0)"><path fill="${bracketColor}" d="M-21 -17.5C-27.5 -9.5 -27.5 9.5 -21 17.5L-13 11C-17.8 5.2 -17.8 -5.2 -13 -11Z"/></g>`,
    `<g transform="translate(${bx} 0)"><path fill="${bracketColor}" d="M21 -17.5C27.5 -9.5 27.5 9.5 21 17.5L13 11C17.8 5.2 17.8 -5.2 13 -11Z"/></g>`,
    `<g transform="scale(${ps})"><path fill-rule="evenodd" fill="${pupilColor}" d="M0 -15A15 15 0 1 0 0 15A15 15 0 1 0 0 -15ZM5 -10A5 5 0 1 1 5 0A5 5 0 1 1 5 -10Z"/></g>`,
  ].join('')
}

function frame(rawT) {
  const t = ((rawT % DURATION) + DURATION) % DURATION

  // Phase curves with gentle overlap for seamless momentum
  const wakeIn = ease(t, 0.15, 1.35)
  const ringExpand = ease(t, 0.4, 1.75)
  const navyWipe = ease(t, 1.55, 2.35)
  const scanLock = ease(t, 1.85, 2.65)
  const toMobile = ease(t, 3.75, 4.95)
  const detectPop = ease(t, 4.65, 5.75)
  const paletteEnter = ease(t, 6.55, 7.65)
  const loopBack = ease(t, 8.65, 9.85)
  const finalSettle = ease(t, 9.35, 10.0)

  const parts = []
  parts.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1500 1000">')
  parts.push('<defs>')
  parts.push('<clipPath id="asv-phone-clip"><rect x="886" y="136" width="378" height="728" rx="40"/></clipPath>')
  parts.push('</defs>')

  // Base white surface
  parts.push('<rect width="1500" height="1000" fill="#FFFFFF"/>')

  // Scene 1: Opening Acoustic Iris on crisp #FFFFFF (t = 0..2.5)
  if (navyWipe < 0.999) {
    const pulseR = mix(72, 260, ringExpand)
    const pulseOp = fmt(ringExpand * (1 - ease(t, 1.15, 1.85)) * 0.45)
    if (pulseOp > 0.005) {
      parts.push(`<circle cx="750" cy="500" r="${fmt(pulseR)}" fill="none" stroke="#00A8C6" stroke-width="5" stroke-opacity="${pulseOp}"/>`)
      parts.push(`<circle cx="750" cy="500" r="${fmt(pulseR * 1.38)}" fill="none" stroke="#00A8C6" stroke-width="3" stroke-opacity="${fmt(pulseOp * 0.55)}"/>`)
    }
    const baseScale = mix(3.2, 3.55, wakeIn)
    const spread = mix(0, 6, wakeIn) * (1 - ease(t, 1.25, 1.85))
    const pScale = mix(1.0, 1.12, Math.sin(wakeIn * Math.PI))
    parts.push(`<g transform="translate(750 500) scale(${fmt(baseScale)})">${irisPaths('#071426', '#00A8C6', '#071426', spread, pScale)}</g>`)
  }

  // Scene 2 + 3: Expanding Deep Navy aperture -> Scanner Lock -> Live Phone UI (t = 1.55..7.65)
  if (navyWipe > 0.001 && paletteEnter < 0.999) {
    const rWipe = mix(0, 960, navyWipe)
    parts.push(`<circle cx="750" cy="500" r="${fmt(rWipe)}" fill="#071426"/>`)
    if (navyWipe > 0.92) {
      parts.push('<rect width="1500" height="1000" fill="#071426"/>')
    }

    // Viewfinder bracket pair expands into wide scanner then shifts into phone screen
    const centerShiftX = mix(750, 390, toMobile)
    const railSpread = mix(140, 490, scanLock) * (1 - 0.55 * toMobile)
    const railY = mix(500, 450, toMobile)
    const railOp = fmt((1 - toMobile) * clamp((navyWipe - 0.25) / 0.4, 0, 1))
    if (railOp > 0.01) {
      parts.push(`<g opacity="${railOp}">`)
      parts.push(`<path d="M${fmt(centerShiftX - railSpread)} ${fmt(railY - 120)}H${fmt(centerShiftX - railSpread - 48)}V${fmt(railY + 120)}H${fmt(centerShiftX - railSpread)}" fill="none" stroke="#20DDF5" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>`)
      parts.push(`<path d="M${fmt(centerShiftX + railSpread)} ${fmt(railY - 120)}H${fmt(centerShiftX + railSpread + 48)}V${fmt(railY + 120)}H${fmt(centerShiftX + railSpread)}" fill="none" stroke="#20DDF5" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>`)
      parts.push('</g>')
    }

    // Headline + spatial telemetry sweeps smoothly from center to left column
    const typeOp = fmt(clamp((scanLock - 0.1) / 0.45, 0, 1) * (1 - ease(t, 6.45, 6.95)))
    if (typeOp > 0.01) {
      const tx = fmt(mix(750, 130, toMobile))
      const anchor = toMobile > 0.35 ? 'start' : 'middle'
      const ty1 = fmt(mix(486, 400, toMobile))
      const ty2 = fmt(mix(586, 496, toMobile))
      parts.push(`<g opacity="${typeOp}">`)
      parts.push(`<text x="${tx}" y="${ty1}" text-anchor="${anchor}" font-family="'DM Sans', system-ui, sans-serif" font-size="88" font-weight="700" letter-spacing="-3" fill="#FFFFFF">See beyond</text>`)
      parts.push(`<text x="${tx}" y="${ty2}" text-anchor="${anchor}" font-family="'DM Sans', system-ui, sans-serif" font-size="88" font-weight="700" letter-spacing="-3" fill="#20DDF5">limits.</text>`)
      const subTx = fmt(mix(750, 130, toMobile))
      const subTy = fmt(mix(656, 568, toMobile))
      parts.push(`<text x="${subTx}" y="${subTy}" text-anchor="${anchor}" font-family="'DM Sans', system-ui, sans-serif" font-size="26" font-weight="400" fill="#94A3B8">Voice-guided sight · Live object &amp; currency scan</text>`)
      parts.push('</g>')
    }

    // Acoustic voice pill on left under headline (visible during phone scene)
    const pillOp = fmt(toMobile * (1 - ease(t, 6.45, 6.95)))
    if (pillOp > 0.01) {
      const px = fmt(mix(40, 130, toMobile))
      parts.push(`<g transform="translate(${px} 628)" opacity="${pillOp}">`)
      parts.push('<rect width="450" height="84" rx="22" fill="#0F213B" stroke="#20DDF5" stroke-opacity="0.45" stroke-width="2"/>')
      parts.push(`<g transform="translate(48 42) scale(0.45)">${irisPaths('#20DDF5', '#FFFFFF', '#FFFFFF', 0, 1)}</g>`)
      parts.push('<text x="92" y="38" font-family="\'DM Sans\', system-ui, sans-serif" font-size="16" font-weight="700" letter-spacing="1.4" fill="#20DDF5">HEY VISION LISTENING</text>')
      parts.push('<text x="92" y="64" font-family="\'DM Sans\', system-ui, sans-serif" font-size="20" font-weight="400" fill="#FFFFFF">"What is in front of me?"</text>')
      parts.push('</g>')
    }

    // Mobile device hardware frame glides in cleanly on right
    if (toMobile > 0.005) {
      const phoneX = fmt(mix(520, 0, toMobile))
      const phoneOp = fmt(clamp(toMobile * 1.4, 0, 1) * (1 - ease(t, 6.45, 6.95)))
      parts.push(`<g transform="translate(${phoneX} 0)" opacity="${phoneOp}">`)
      parts.push('<rect x="865" y="270" width="6" height="58" rx="3" fill="#334155"/>')
      parts.push('<rect x="865" y="344" width="6" height="58" rx="3" fill="#334155"/>')
      parts.push('<rect x="1279" y="310" width="6" height="84" rx="3" fill="#334155"/>')
      parts.push('<rect x="870" y="120" width="410" height="760" rx="52" fill="#0F172A" stroke="#334155" stroke-width="5"/>')
      parts.push('<rect x="886" y="136" width="378" height="728" rx="40" fill="#071426"/>')
      parts.push('<rect x="1020" y="150" width="110" height="26" rx="13" fill="#020617"/>')
      parts.push('<text x="912" y="168" font-family="\'DM Sans\', system-ui, sans-serif" font-size="16" font-weight="700" fill="#FFFFFF">9:41</text>')
      parts.push('<rect x="1206" y="153" width="24" height="11" rx="3" fill="none" stroke="#FFFFFF" stroke-width="1.8"/>')
      parts.push('<rect x="1208" y="155" width="18" height="7" rx="1.5" fill="#20DDF5"/>')
      parts.push(`<g transform="translate(920 218) scale(0.32)">${irisPaths('#20DDF5', '#FFFFFF', '#FFFFFF', 0, 1)}</g>`)
      parts.push('<text x="948" y="225" font-family="\'DM Sans\', system-ui, sans-serif" font-size="20" font-weight="700" fill="#FFFFFF">Object Detection</text>')
      // Camera frame inside phone
      parts.push('<rect x="904" y="256" width="342" height="320" rx="24" fill="#0B1C33" stroke="#1E3A5F" stroke-width="2"/>')
      parts.push('<path d="M928 302V280H950M1200 280H1222V302M928 530V552H950M1200 552H1222V530" stroke="#20DDF5" stroke-width="4" stroke-linecap="round" fill="none"/>')
      // Laptop icon + detection lock
      const targetScale = fmt(mix(0.84, 1, detectPop))
      parts.push(`<g transform="translate(1075 410) scale(${targetScale}) translate(-1075 -410)">`)
      parts.push('<rect x="985" y="340" width="180" height="114" rx="10" fill="#132D4E" stroke="#20DDF5" stroke-width="3"/>')
      parts.push('<path d="M968 462H1182L1196 484H954Z" fill="#1E3A5F"/>')
      parts.push('<rect x="1002" y="356" width="146" height="82" rx="4" fill="#071426"/>')
      parts.push('<rect x="1014" y="372" width="76" height="10" rx="4" fill="#20DDF5"/>')
      parts.push(`<rect x="985" y="308" width="194" height="28" rx="8" fill="#20DDF5" opacity="${fmt(detectPop)}"/>`)
      parts.push(`<text x="998" y="328" font-family="'DM Sans', system-ui, sans-serif" font-size="14" font-weight="700" fill="#071426" opacity="${fmt(detectPop)}">LAPTOP · 94% · CENTER</text>`)
      parts.push('</g>')
      // Result card & CTA
      parts.push('<rect x="904" y="594" width="342" height="112" rx="20" fill="#0F213B" stroke="#20DDF5" stroke-opacity="0.3"/>')
      parts.push('<text x="924" y="624" font-family="\'DM Sans\', system-ui, sans-serif" font-size="13" font-weight="700" letter-spacing="1.4" fill="#20DDF5">SPOKEN RESULT</text>')
      parts.push('<text x="924" y="656" font-family="\'DM Sans\', system-ui, sans-serif" font-size="19" font-weight="700" fill="#FFFFFF">Laptop ahead (42% frame)</text>')
      parts.push('<text x="924" y="684" font-family="\'DM Sans\', system-ui, sans-serif" font-size="16" font-weight="400" fill="#94A3B8">Screen: AI Smart Vision</text>')
      parts.push('<rect x="904" y="724" width="342" height="58" rx="18" fill="#20DDF5"/>')
      parts.push('<text x="1004" y="760" font-family="\'DM Sans\', system-ui, sans-serif" font-size="20" font-weight="700" fill="#071426">Live Scan Active</text>')
      parts.push('<rect x="1015" y="838" width="120" height="5" rx="2.5" fill="#475569"/>')
      parts.push('</g>')
    }
  }

  // Scene 4: Staggered Approved Color Palette Sweep (t = 6.55..9.85)
  if (paletteEnter > 0.001 && finalSettle < 0.999) {
    const swatches = [
      { name: 'Signal Cyan', hex: '#00A8C6', bg: '#00A8C6', fg: '#FFFFFF', mark: '#FFFFFF', delay: 0.0 },
      { name: 'Deep Navy', hex: '#071426', bg: '#071426', fg: '#FFFFFF', mark: '#20DDF5', delay: 0.14 },
      { name: 'Electric Pulse', hex: '#20DDF5', bg: '#20DDF5', fg: '#071426', mark: '#071426', delay: 0.28 },
      { name: 'Pure White', hex: '#FFFFFF', bg: '#FFFFFF', fg: '#071426', mark: '#00A8C6', delay: 0.42 },
    ]
    const colW = 375
    swatches.forEach((sw, idx) => {
      const enter = ease(t, 6.55 + sw.delay, 7.25 + sw.delay)
      const exitX = loopBack > 0 ? mix(0, idx < 3 ? -1500 : 0, loopBack) : 0
      const startX = idx * colW
      const ySlide = mix(1040, 0, enter)
      const wGrow = idx === 3 && loopBack > 0 ? mix(colW, 1500, loopBack) : colW + 2
      const xPos = idx === 3 && loopBack > 0 ? mix(startX, 0, loopBack) : startX + exitX
      if (enter > 0.002) {
        parts.push(`<g transform="translate(${fmt(xPos)} ${fmt(ySlide)})">`)
        parts.push(`<rect width="${fmt(wGrow)}" height="1000" fill="${sw.bg}"/>`)
        const textFade = fmt(enter * (1 - loopBack * 1.4))
        if (textFade > 0.01) {
          parts.push(`<g opacity="${clamp(textFade, 0, 1)}">`)
          parts.push(`<g transform="translate(88 150) scale(0.9)">${irisPaths(sw.mark, sw.mark, sw.mark, 0, 1)}</g>`)
          parts.push(`<text x="40" y="830" font-family="'DM Sans', system-ui, sans-serif" font-size="34" font-weight="700" fill="${sw.fg}">${sw.name}</text>`)
          parts.push(`<text x="40" y="875" font-family="'DM Sans', system-ui, sans-serif" font-size="22" font-weight="400" fill="${sw.fg}">${sw.hex}</text>`)
          parts.push('</g>')
        }
        parts.push('</g>')
      }
    })
  }

  // Scene 5: Smooth convergence back to exact frame(0) state (t = 8.65..10.0)
  if (loopBack > 0.001) {
    const enterMark = ease(t, 8.85, 9.85)
    const cx = fmt(mix(1240, 750, enterMark))
    const cy = fmt(mix(500, 500, enterMark))
    const sc = fmt(mix(1.2, 3.2, enterMark))
    const op = fmt(clamp(enterMark * 1.2, 0, 1))
    parts.push(`<g transform="translate(${cx} ${cy}) scale(${sc})" opacity="${op}">${irisPaths('#071426', '#00A8C6', '#071426', 0, 1)}</g>`)
  }

  parts.push('</svg>')
  return parts.join('')
}
