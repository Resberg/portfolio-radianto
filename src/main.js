import '@fontsource/poppins/latin-400.css'
import '@fontsource/poppins/latin-500.css'
import '@fontsource/poppins/latin-600.css'
import './style.css'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'
import projects from './projects.json'
import cvPage from '../cv/cv.html?raw'
import { createStage } from './stage.js'
import { foldSound, unlock } from './sound.js'

gsap.registerPlugin(ScrollTrigger)
if (import.meta.env.DEV && location.search === "?slow") gsap.globalTimeline.timeScale(0.12)
const $ = (s, c = document) => c.querySelector(s)
const $$ = (s, c = document) => [...c.querySelectorAll(s)]
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n }
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
const src = id => `./img/${id}.webp`
history.scrollRestoration = 'manual'

/* ---------- projects ---------- */
const LOOK = [ // model and background per project, same order as projects.json
  ['Book', '#addac3'], ['Box', '#8f3f80', true], ['Bag', '#dba3cf'], ['Gate', '#5b2a78', true],
  ['Phone', '#8fb4e8'], ['Monitor', '#c4dd98'], ['Desk', '#2c3f78', true], ['Sketch', '#ded9d0'],
]
/** Instagram-style swipe that loops, drawn on the 3D phone. The real slides stay on top, invisible, to take the swipes: a copy of the last slide sits before the first and vice versa, and landing on a copy jumps to the real one. */
function carousel(p) {
  const n = p.images.length
  const slide = j => el('img', { src: src(p.images[j]), alt: p.captions[j], decoding: 'sync', fetchPriority: 'low', draggable: false })
  const copy = j => { const c = slide(j); c.alt = ''; return c }
  const track = el('div', { className: 'track', tabIndex: 0 }, copy(n - 1), ...p.images.map((_, j) => slide(j)), copy(0))
  track.setAttribute('role', 'group')
  track.setAttribute('aria-label', `${p.title}, ${n} slides`)
  track.setAttribute('data-lenis-prevent-horizontal', '')
  const dots = el('div', { className: 'dots', ariaHidden: 'true' }, ...p.images.map(() => el('i')))
  const width = () => track.scrollWidth / (n + 2)
  let now = p.start ?? 0
  const screen = el('canvas', { width: 720, height: 1417, className: 'screen', hidden: true }), g = screen.getContext('2d')
  screen.version = 0
  const paint = () => {
    const [head, post] = [210, 899], x = width() ? track.scrollLeft / width() : 1
    g.fillStyle = '#0c0f14'; g.fillRect(0, 0, 720, 1417)
    for (const j of [Math.floor(x), Math.floor(x) + 1]) {
      const im = track.children[j]
      if (im?.naturalWidth) g.drawImage(im, Math.round((j - x) * 720), head, 721, post)
    }
    g.fillStyle = '#f2b84b'; g.beginPath(); g.arc(72, 150, 30, 0, 7); g.fill()
    g.fillStyle = '#fff'; g.font = '600 27px "Poppins", sans-serif'; g.fillText('ukmkarate.pnjofficial', 120, 160)
    g.beginPath(); g.roundRect(270, 34, 180, 44, 22); g.fillStyle = '#000'; g.fill()
    for (let j = 0; j < n; j++) {
      g.globalAlpha = j === now ? 1 : 0.35; g.fillStyle = '#fff'
      g.beginPath(); g.arc(360 + (j - (n - 1) / 2) * 30, 1160, j === now ? 9 : 7, 0, 7); g.fill()
    }
    g.globalAlpha = 1; g.font = '600 31px "Poppins", sans-serif'; g.fillText('We’re Back On Fire!', 42, 1250)
    screen.version++
  }
  const mark = () => [...dots.children].forEach((d, j) => d.classList.toggle('on', j === now))
  const go = d => track.scrollTo({ left: (Math.round(track.scrollLeft / width()) + d) * width(), behavior: reduced ? 'auto' : 'smooth' })
  track.addEventListener('scroll', () => {
    const w = width(), x = track.scrollLeft
    if (!track.clientWidth) return
    now = (Math.round(x / w) - 1 + n) % n
    mark()
    paint()
    if (x <= 1) track.scrollLeft = n * w
    else if (x >= (n + 1) * w - 1) track.scrollLeft = w
  }, { passive: true })
  // Also places the first slide, and restores the current one after a resize or a filter change.
  new ResizeObserver(() => { if (track.clientWidth) track.scrollLeft = (now + 1) * width(); paint() }).observe(track)
  track.addEventListener('load', paint, true)
  document.fonts.load('600 20px "Poppins"').then(paint)
  mark()
  // Touch swipes are native; a mouse needs to drag the slides itself.
  track.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button) return
    let moved = 0, x = e.clientX
    track.style.scrollSnapType = 'none'
    const move = m => { const d = m.clientX - x; x = m.clientX; moved += d; track.scrollLeft -= d }
    const up = () => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up)
      const w = width(), past = Math.abs(moved) > w * 0.12 ? -Math.sign(moved) * 0.38 : 0
      track.scrollTo({ left: Math.round(track.scrollLeft / w + past) * w, behavior: reduced ? 'auto' : 'smooth' })
      setTimeout(() => { track.style.scrollSnapType = '' }, 600)
    }
    addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up)
  })
  const arrow = (d, label, sign) => { const b = el('button', { type: 'button', className: 'arrow', textContent: sign, onclick: () => go(d) }); b.setAttribute('aria-label', label); return b }
  return el('div', { className: 'carousel' }, track, arrow(-1, 'Previous slide', '←'), arrow(1, 'Next slide', '→'), dots, screen)
}

const articles = projects.map((p, i) => {
  const [model, bg, dark] = LOOK[i]
  const slot = el('div', { className: 'slot' }, p.carousel ? carousel(p) : el('img', { src: src(p.cover), alt: '', loading: 'lazy' }))
  slot.dataset.model = model
  slot.append(
    el('span', { className: 'artboard', textContent: `Artboard ${i + 1}: ${p.tools}` }),
    el('div', { className: 'swatches', ariaHidden: 'true' }, ...p.palette.map(c => { const s = el('i', { textContent: c }); s.style.setProperty('--c', c); return s })))
  const thumbs = p.carousel ? '' : el('div', { className: 'thumbs' }, ...p.images.map((id, j) => {
    const b = el('button', { type: 'button', onclick: () => openProject(i, j) }, el('img', { src: src(id), alt: p.captions[j], loading: 'lazy' }))
    b.setAttribute('aria-label', `Open ${p.title}: ${p.captions[j]}`)
    return b
  }))
  const a = el('article', { className: 'project' },
    el('div', { className: 'copy' },
      el('p', { className: 'meta', textContent: p.label }), el('h3', { textContent: p.title }), el('p', { className: 'desc', textContent: p.desc }), p.team ? el('p', { className: 'team', textContent: p.team }) : '', thumbs,
      el('button', { type: 'button', className: 'button', textContent: 'View project', onclick: () => openProject(i) })),
    slot)
  a.dataset.bg = bg
  if (dark) a.dataset.dark = ''
  a.dataset.category = p.category
  return a
})
$('#projects').append(...articles)

const FILTERS = { All: 'All work', Packaging: 'Packaging', Books: 'Books & editorial', Event: 'Event design', 'Social media': 'Social media', '3D': '3D', Illustration: 'Illustration' }
$('.filters').append(...Object.entries(FILTERS).map(([key, label]) => {
  const b = el('button', { type: 'button', textContent: label, onclick: () => {
    $$('.filters button').forEach(x => x.setAttribute('aria-pressed', x === b))
    articles.forEach(a => { a.hidden = key !== 'All' && a.dataset.category !== key })
    ScrollTrigger.refresh()
  } })
  b.setAttribute('aria-pressed', key === 'All')
  return b
}))

/* ---------- dialogs ---------- */
const dialog = $('#detail')
function openProject(i, focusImage = 0) {
  const p = projects[i], n = projects.length
  const figures = p.images.map((id, j) => el('figure', {}, el('img', { src: src(id), alt: p.captions[j] }), el('figcaption', { textContent: p.captions[j] })))
  $('#detail-content').replaceChildren(
    el('p', { textContent: p.label }), el('h2', { id: 'detail-title', textContent: p.title }), el('p', { textContent: p.desc }), ...(p.team ? [el('p', { textContent: p.team })] : []), el('p', { textContent: `Tools: ${p.tools}` }),
    el('div', { className: 'gallery' }, ...figures),
    el('div', { className: 'dialog-nav' },
      el('button', { type: 'button', textContent: 'Previous project', onclick: () => openProject((i + n - 1) % n) }),
      el('button', { type: 'button', textContent: 'Next project', onclick: () => openProject((i + 1) % n) })))
  if (!dialog.open) { dialog.showModal(); lenis?.stop() }
  dialog.scrollTop = 0
  if (focusImage) figures[focusImage].querySelector('img').decode().catch(() => {}).then(() => figures[focusImage].scrollIntoView({ block: 'center' }))
}
// PDF preview: the very page the PDF is printed from, kept in a shadow root with its own print styles.
const cv = $('#cv'), view = $('.cv'), sheet = $('.sheet'), zoom = $('#cv-zoom')
const cvDoc = new DOMParser().parseFromString(cvPage, 'text/html')
cvDoc.body.part = 'page'
sheet.attachShadow({ mode: 'open' }).append(...cvDoc.querySelectorAll('style'), cvDoc.body)
new ResizeObserver(() => sheet.style.setProperty('--fit', sheet.clientWidth / (210 * 96 / 25.4))).observe(sheet)
const setZoom = (on, x = 0.5, y = 0) => {
  zoom.setAttribute('aria-pressed', on)
  view.scrollTo({ left: x * sheet.offsetWidth - view.clientWidth / 2, top: y * sheet.offsetHeight - view.clientHeight / 2, behavior: 'instant' })
}
zoom.onclick = () => setZoom(zoom.getAttribute('aria-pressed') !== 'true')
sheet.onclick = e => {
  if (e.composedPath().some(n => n.tagName === 'A') || String(getSelection())) return
  const at = sheet.getBoundingClientRect()
  setZoom(zoom.getAttribute('aria-pressed') !== 'true', (e.clientX - at.left) / at.width, (e.clientY - at.top) / at.height)
}
$('#cv-open').onclick = e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey) return // new-tab clicks still get the PDF
  e.preventDefault()
  cv.showModal(); setZoom(false); lenis?.stop()
}
$('#cv-close').onclick = () => cv.close()
$('#close').onclick = () => dialog.close()
for (const d of [dialog, cv]) {
  d.setAttribute('data-lenis-prevent', '')
  d.addEventListener('click', e => { if (e.target === d) d.close() })
  d.addEventListener('close', () => lenis?.start())
}

/* ---------- text pieces ---------- */
$$('.hero h1 > span').forEach(s => s.replaceChildren(...[...s.textContent].map(c => el('b', { textContent: c }))))
const skills = ['Packaging', 'Book design', 'Social media', 'Event design', '3D visualization', 'Illustration', 'Editorial']
$('.ribbon-track').append(...[...skills, ...skills, ...skills, ...skills].map(t => el('span', { textContent: t })))

/* ---------- scrolling ---------- */
let lenis = null
if (!reduced) {
  lenis = new Lenis({ lerp: 0.1, anchors: true })
  lenis.on('scroll', ScrollTrigger.update)
  lenis.stop()
}
let stage = null
gsap.ticker.lagSmoothing(0)
gsap.ticker.add(t => { lenis?.raf(t * 1000); stage?.render(t) }) // one loop, so models never trail the page

function scrollMotion() {
  // Background follows the section in the middle of the screen.
  const paint = (bg, dark) => gsap.to('body', { backgroundColor: bg, color: dark ? '#f5f0e7' : '#20241d', duration: reduced ? 0 : 0.6, overwrite: true })
  $$('[data-bg]').forEach(s => ScrollTrigger.create({
    trigger: s, start: 'top 55%', end: 'bottom 55%',
    onToggle: t => t.isActive && paint(s.dataset.bg, 'dark' in s.dataset),
  }))
  ScrollTrigger.create({ trigger: '.hero', start: 'top top', end: 'bottom 55%', onEnterBack: () => paint('#f2b84b') })
  if (reduced) return

  gsap.to('.hero h1 b', { yPercent: i => -40 - (i * 37 % 90), rotation: i => (i % 2 ? 1 : -1) * (6 + i * 5 % 14), ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } })
  gsap.to('.portrait', { yPercent: 14, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } })

  const loop = gsap.to('.ribbon-track', { xPercent: -50, duration: 26, ease: 'none', repeat: -1 })
  lenis.on('scroll', ({ velocity }) => gsap.to(loop, { timeScale: 1 + Math.min(Math.abs(velocity) * 0.15, 5), duration: 0.4, overwrite: true }))

  $$('[data-rise]').forEach(h => {
    h.setAttribute('aria-label', h.textContent)
    h.replaceChildren(...h.textContent.split(' ').flatMap(w => {
      const s = el('span', { textContent: w, ariaHidden: 'true' }); s.style.display = 'inline-block'
      return [s, ' ']
    }))
    gsap.from(h.children, { yPercent: 90, rotation: 7, opacity: 0, transformOrigin: '0 100%', duration: 1, ease: 'expo.out', stagger: 0.09, scrollTrigger: { trigger: h, start: 'top 85%' } })
  })
  articles.forEach(a => gsap.from($('.copy', a).children, { y: 70, opacity: 0, duration: 0.9, ease: 'expo.out', stagger: 0.07, scrollTrigger: { trigger: a, start: 'top 55%' } }))

  const copy = $('.about-copy')
  copy.replaceChildren(...copy.textContent.split(' ').flatMap(w => [el('span', { textContent: w }), ' ']))
  gsap.from(copy.children, { opacity: 0.16, stagger: 0.1, ease: 'none', scrollTrigger: { trigger: copy, start: 'top 80%', end: 'bottom 50%', scrub: true } })
}

/* ---------- loading and intro ---------- */
const cut = $('.cut'), count = $('#count'), load = { real: 0, shown: 0 }
const showLoad = () => {
  count.textContent = `${Math.round(load.shown * 100)}%`
  cut.style.strokeDashoffset = 1 - load.shown
}
const progressTo = v => gsap.to(load, { shown: v, duration: reduced ? 0 : 0.9, ease: 'power2.out', overwrite: true, onUpdate: showLoad })

function reveal() {
  document.body.classList.remove('loading')
  $('.loader').remove()
  lenis?.start()
  ScrollTrigger.refresh()
  if (location.hash.length > 1) document.getElementById(location.hash.slice(1))?.scrollIntoView()
}

/** Folding sounds for a box timeline. */
function hear(box) {
  let last = box.clip
  return () => { foldSound(last, box.clip); last = box.clip }
}

function intro(hero) {
  const box = hero.find(a => a.name === 'Box'), rest = hero.filter(a => a !== box)
  const svg = $('.dieline'), r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal
  const px = r.width / vb.width
  const from = { x: r.left - vb.x * px, y: r.top - vb.y * px, s: px, flat: true }
  box.from = from; box.k = 0; box.clip = 0
  rest.forEach(a => { a.k = 0; a.from = { x: innerWidth / 2, y: innerHeight * 0.42, s: 0 } })
  const letters = $$('.hero h1 b')

  return gsap.timeline({ onUpdate: hear(box), onComplete: () => hero.forEach(a => { a.from = null; a.clip = null; a.k = 1; a.holder.position.copy(a.center) }) })
    .to('.crease', { opacity: 1, duration: 0.3 })
    .set(box, { k: 0.0001 }, '+=0.15')
    .to('.dieline', { opacity: 0, duration: 0.35 })
    .to('.loader-text', { opacity: 0, y: 30, duration: 0.4 }, '<')
    .to(box, { clip: 0.7, duration: 1.35, ease: 'power2.inOut' }, '<0.1')
    .to(from, { x: innerWidth / 2, y: innerHeight * 0.55, s: Math.min(px * 1.15, innerHeight * 0.2), duration: 1.2, ease: 'power3.inOut' }, '<')
    .add(reveal)
    .add('burst')
    .to(rest, { k: 1, duration: 1.25, ease: 'back.out(1.25)', stagger: 0.06 }, 'burst')
    .from(letters, { yPercent: 130, rotation: 14, opacity: 0, duration: 1, ease: 'expo.out', stagger: 0.03 }, 'burst')
    .from('.portrait', { y: '100%', duration: 1.2, ease: 'expo.out' }, 'burst+=0.1')
    .to(box, { clip: 1, duration: 0.6, ease: 'power2.inOut' }, 'burst+=0.45')
    .to(box, { k: 1, duration: 1, ease: 'expo.inOut' }, 'burst+=0.5')
    .from(['.nav', '.hero-foot'], { opacity: 0, y: i => i ? 40 : -40, duration: 0.8, ease: 'expo.out' }, 'burst+=0.8')
}

/** Rejects after `seconds` of loading. A tab in the background does not animate, so that time does not count. */
const timeLimit = seconds => new Promise((_, reject) => {
  const id = setInterval(() => {
    if (document.hidden || --seconds > 0) return
    clearInterval(id)
    reject(new Error('Loading took too long'))
  }, 1000)
})

async function start() {
  // A tap during the loader turns the sound on.
  const wake = async () => { try { await unlock() } catch { /* no audio here, stay silent */ } }
  const taps = ['pointerup', 'keydown']
  taps.forEach(t => addEventListener(t, wake))
  try {
    const limit = timeLimit(15)
    const [s] = await Promise.race([limit, Promise.all([
      createStage($('#stage'), { reduced, onProgress: p => progressTo(p * 0.9) }),
      document.fonts.load('800 20px "Montserrat Variable"'),
      document.fonts.load('500 20px "Poppins"'),
      $('.portrait').decode().catch(() => {}),
    ])])
    const hero = $$('.hero-slots [data-model]').map(slot => s.add(slot, { kind: 'hero' }))
    $$('.project [data-model]').forEach(slot => s.add(slot, { kind: 'project' }))
    s.add($('[data-unfold]'), { kind: 'unfold' })
    await Promise.race([limit, progressTo(1)])
    if (!reduced) wake() // already allowed for some returning visitors
    const tl = reduced ? reveal() : intro(hero)
    stage = s
    // Hero letters are moved by both the intro and the scroll, so hand over only once the intro is done.
    if (tl) {
      await tl
      const box = hero.find(a => a.name === 'Box'), button = $('#refold')
      button.disabled = false
      button.onclick = async () => {
        if (box.clip !== null) return // still folding
        // Fly to the middle, open into the full dieline, fold up again, fly home.
        const size = Math.min(innerWidth * 0.9 / 3.44, innerHeight * 0.76 / 3.45), middle = innerWidth / 2
        const from = { x: middle + size * 1.02, y: innerHeight * 0.52, s: size, z: 2, flat: true } // z: in front of the other objects
        box.clip = 1
        box.from = from
        await Promise.race([wake(), new Promise(r => setTimeout(r, 300))]) // fold anyway if audio never starts
        gsap.timeline({ onUpdate: hear(box), onComplete: () => { box.clip = box.from = null; box.holder.position.copy(box.center) } })
          .to(box, { k: 0.0001, duration: 0.9, ease: 'power3.inOut' })
          .to(box, { clip: 0, duration: 0.9, ease: 'power2.inOut' }, '<0.1')
          .to(box, { clip: 1, duration: 2.4, ease: 'power1.inOut' }, '+=0.7')
          .to(from, { x: middle, s: Math.min(size, innerHeight * 0.24), duration: 2, ease: 'power2.inOut' }, '<')
          .to(box, { k: 1, duration: 0.9, ease: 'expo.inOut' })
      }
    }
    if (import.meta.env.DEV) window.__dev = { stage: s, lenis, gsap }
  } catch (err) {
    console.error('3D stage unavailable, showing images instead.', err)
    stage = null
    document.body.classList.add('no-3d')
    if ($('.loader')) reveal()
  }
  taps.forEach(t => removeEventListener(t, wake))
  scrollMotion()
}
start()
