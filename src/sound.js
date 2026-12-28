// Paper sounds made from noise, so there is no audio file to download.
let ctx, out, paper

/** Browsers keep audio off until the visitor taps or presses a key. Call this from that event. */
export function unlock() {
  if (!ctx) {
    ctx = new AudioContext()
    out = ctx.createGain()
    out.gain.value = 1.1
    const limiter = ctx.createDynamicsCompressor() // folds that land together stay loud without distorting
    limiter.threshold.value = -10
    limiter.ratio.value = 12
    limiter.attack.value = 0.001
    const soft = ctx.createBiquadFilter() // paper is crisp, not hissy
    soft.frequency.value = 5500
    out.connect(soft).connect(limiter).connect(ctx.destination)
    paper = crackle()
  }
  return ctx.resume()
}

/** Two seconds of paper: thousands of tiny crackles, mostly faint, in uneven clusters. */
function crackle() {
  const rate = ctx.sampleRate, buffer = ctx.createBuffer(1, rate * 2, rate), d = buffer.getChannelData(0)
  let cluster = 1
  for (let n = 0; n < 2600; n++) {
    if (n % 40 === 0) cluster = 0.35 + Math.random() * 0.65
    const start = Math.floor((n + Math.random()) / 2600 * d.length), decay = rate * (0.0003 + Math.random() ** 2 * 0.003)
    const level = cluster * (0.08 + 0.92 * Math.random() ** 3)
    for (let i = 0; i < decay * 5 && start + i < d.length; i++) d[start + i] += (Math.random() * 2 - 1) * level * Math.exp(-i / decay)
  }
  return buffer
}

function rustle(type, from, to, attack, length, volume) {
  const t = ctx.currentTime, src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain()
  src.buffer = paper
  src.loop = true
  filter.type = type
  filter.frequency.setValueAtTime(from, t)
  filter.frequency.exponentialRampToValueAtTime(to, t + length)
  gain.gain.setValueAtTime(0.0001, t)
  gain.gain.exponentialRampToValueAtTime(volume, t + attack)
  gain.gain.exponentialRampToValueAtTime(0.0001, t + length)
  src.connect(filter).connect(gain).connect(out)
  src.start(t, Math.random() * 1.9)
  src.stop(t + length)
}
const slide = () => rustle('highpass', 900, 1800, 0.12, 0.65, 0.9)
const snap = volume => {
  rustle('highpass', 1500, 2500, 0.002, 0.16, volume * 12) // crease
  rustle('lowpass', 500, 180, 0.004, 0.1, volume * 10) // board
}

// Where each part of the "Fold" clip in blender/build.py moves or closes: walls, back, bottom flaps, bottom lid, top flaps, top lid.
const FOLDS = [[0.01, slide], [0.33, () => snap(0.6)], [0.45, () => snap(0.7)], [0.59, () => snap(0.4)], [0.69, () => snap(0.8)], [0.72, slide], [0.87, () => snap(0.4)], [0.98, () => snap(1)]]

/** Plays every fold the clip passed while moving from `a` to `b` (0-1). Opening the box is one slide. */
export function foldSound(a, b) {
  if (ctx?.state !== 'running') return
  if (b < a) { if (a === 1) slide(); return }
  for (const [at, play] of FOLDS) if (a < at && b >= at) play()
}
