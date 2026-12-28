// Paper sounds made from noise, so there is no audio file to download.
let ctx, out, paper

/** Browsers keep audio off until the visitor taps or presses a key. Call this from that event. */
export function unlock() {
  if (!ctx) {
    ctx = new AudioContext()
    out = ctx.createBiquadFilter() // paper has no bass: anything low reads as a thud
    out.type = 'highpass'
    out.frequency.value = 700
    const limiter = ctx.createWaveShaper() // rounds off the loudest peaks
    limiter.curve = Float32Array.from({ length: 1025 }, (_, i) => Math.tanh((i / 512 - 1) * 1.6))
    out.connect(limiter).connect(ctx.destination)
    paper = rubbing()
  }
  return ctx.resume()
}

/** Two seconds of paper rubbing on paper: a soft hiss whose strength wanders, with small crinkles that swell instead of click. */
function rubbing() {
  const rate = ctx.sampleRate, buffer = ctx.createBuffer(1, rate * 2, rate), d = buffer.getChannelData(0), force = new Float32Array(d.length)
  let level = 0.5, target = 0.5
  for (let i = 0; i < d.length; i++) {
    if (i % Math.round(rate * 0.012) === 0) target = 0.3 + 0.7 * Math.random() ** 2
    force[i] = level += (target - level) * 160 / rate
  }
  for (let n = 0; n < 260; n++) {
    const start = Math.floor(Math.random() * d.length), length = rate * (0.006 + Math.random() * 0.016), extra = 0.8 * Math.random() ** 2
    for (let i = 0; i < length; i++) force[(start + i) % d.length] += extra * Math.sin(Math.PI * i / length) ** 2
  }
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * force[i]
  return buffer
}

const SWELL = Array.from({ length: 65 }, (_, i) => Math.sin(Math.PI * (i / 64) ** 0.8) ** 2) // rises softly, fades slower

function rustle(from, to, length, volume) {
  const t = ctx.currentTime, src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain()
  src.buffer = paper
  src.loop = true
  filter.type = 'bandpass'
  filter.Q.value = 0.5
  filter.frequency.setValueAtTime(from, t)
  filter.frequency.exponentialRampToValueAtTime(to, t + length)
  gain.gain.value = 0
  gain.gain.setValueCurveAtTime(SWELL.map(v => v * volume), t, length)
  src.connect(filter).connect(gain).connect(out)
  src.start(t, Math.random() * 1.9)
  src.stop(t + length)
}
const slide = () => rustle(2200, 3600, 0.9, 1)
const fold = volume => rustle(3800, 2400, 0.55, volume * 1.5)

// Where each part of the "Fold" clip in blender/build.py moves or closes: walls, back, bottom flaps, bottom lid, top flaps, top lid.
const FOLDS = [[0.01, slide], [0.33, () => fold(0.6)], [0.45, () => fold(0.7)], [0.59, () => fold(0.5)], [0.69, () => fold(0.8)], [0.72, slide], [0.87, () => fold(0.5)], [0.98, () => fold(1)]]

/** Plays every fold the clip passed while moving from `a` to `b` (0-1). Opening the box is one slide. */
export function foldSound(a, b) {
  if (ctx?.state !== 'running') return
  if (b < a) { if (a === 1) slide(); return }
  for (const [at, play] of FOLDS) if (a < at && b >= at) play()
}
