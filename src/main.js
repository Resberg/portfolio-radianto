import '@fontsource-variable/bricolage-grotesque'
import './style.css'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'
import projects from './projects.json'
import { createStage } from './stage.js'

gsap.registerPlugin(ScrollTrigger)
if (import.meta.env.DEV && location.search === "?slow") gsap.globalTimeline.timeScale(0.12)
const $ = (s, c = document) => c.querySelector(s)
const $$ = (s, c = document) => [...c.querySelectorAll(s)]
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n }
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
const src = id => `./img/${id}.webp`
history.scrollRestoration = 'manual'

/* ---------- projects ---------- */
const LOOK = [ // model (null = show the cover image) and background per project, same order as projects.json
  ['Book', '#addac3'], ['Box', '#8f3f80', true], ['Bag', '#dba3cf'], [null, '#5b2a78', true],
  [null, '#8fb4e8'], [null, '#c4dd98'], ['Calendar', '#e8674a'], ['Sketch', '#ded9d0'],
]
const articles = projects.map((p, i) => {
  const [model, bg, dark] = LOOK[i]
  const slot = el('div', { className: 'slot' }, el('img', { src: src(p.cover), alt: '', loading: 'lazy' }))
  if (model) slot.dataset.model = model
  else slot.classList.add('flat')
  const thumbs = el('div', { className: 'thumbs' }, ...p.images.map((id, j) => {
    const b = el('button', { type: 'button', onclick: () => openProject(i, j) }, el('img', { src: src(id), alt: p.captions[j], loading: 'lazy' }))
    b.setAttribute('aria-label', `Open ${p.title}: ${p.captions[j]}`)
    return b
  }))
  const a = el('article', { className: 'project' },
    el('div', { className: 'copy' },
      el('p', { className: 'meta', textContent: p.label }), el('h3', { textContent: p.title }), el('p', { className: 'desc', textContent: p.desc }), thumbs,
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

/* ---------- project dialog ---------- */
const dialog = $('#detail')
function openProject(i, focusImage = 0) {
  const p = projects[i], n = projects.length
  const figures = p.images.map((id, j) => el('figure', {}, el('img', { src: src(id), alt: p.captions[j] }), el('figcaption', { textContent: p.captions[j] })))
  $('#detail-content').replaceChildren(
    el('p', { textContent: p.label }), el('h2', { id: 'detail-title', textContent: p.title }), el('p', { textContent: p.desc }), el('p', { textContent: `Tools: ${p.tools}` }),
    el('div', { className: 'gallery' }, ...figures),
    el('div', { className: 'dialog-nav' },
      el('button', { type: 'button', textContent: 'Previous project', onclick: () => openProject((i + n - 1) % n) }),
      el('button', { type: 'button', textContent: 'Next project', onclick: () => openProject((i + 1) % n) })))
  if (!dialog.open) { dialog.showModal(); lenis?.stop() }
  dialog.scrollTop = 0
  if (focusImage) figures[focusImage].querySelector('img').decode().catch(() => {}).then(() => figures[focusImage].scrollIntoView({ block: 'center' }))
}
dialog.setAttribute('data-lenis-prevent', '')
$('#close').onclick = () => dialog.close()
dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close() })
dialog.addEventListener('close', () => lenis?.start())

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

function intro(hero) {
  const box = hero.find(a => a.name === 'Box'), rest = hero.filter(a => a !== box)
  const svg = $('.dieline'), r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal
  const px = r.width / vb.width
  const from = { x: r.left - vb.x * px, y: r.top - vb.y * px, s: px, flat: true }
  box.from = from; box.k = 0; box.clip = 0
  rest.forEach(a => { a.k = 0; a.from = { x: innerWidth / 2, y: innerHeight * 0.42, s: 0 } })
  const letters = $$('.hero h1 b')

  return gsap.timeline({ onComplete: () => hero.forEach(a => { a.from = null; a.clip = null; a.k = 1; a.holder.position.copy(a.center) }) })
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

async function start() {
  try {
    const [s] = await Promise.all([
      createStage($('#stage'), { reduced, onProgress: p => progressTo(p * 0.9) }),
      document.fonts.load('700 20px "Bricolage Grotesque Variable"'),
      $('.portrait').decode().catch(() => {}),
    ])
    const hero = $$('.hero-slots [data-model]').map(slot => s.add(slot, { kind: 'hero' }))
    $$('.project [data-model]').forEach(slot => s.add(slot, { kind: 'project' }))
    s.add($('[data-unfold]'), { kind: 'unfold' })
    await progressTo(1)
    const tl = reduced ? reveal() : intro(hero)
    stage = s
    // Hero letters are moved by both the intro and the scroll, so hand over only once the intro is done.
    if (tl) await tl
    if (import.meta.env.DEV) window.__dev = { stage: s, lenis, gsap }
  } catch (err) {
    console.error('3D stage unavailable, showing images instead.', err)
    stage = null
    document.body.classList.add('no-3d')
    if ($('.loader')) reveal()
  }
  scrollMotion()
}
start()
