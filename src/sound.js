// Cardboard sounds made from noise, so there is no audio file to download.
let ctx, out, noise

/** Browsers keep audio off until the visitor taps or presses a key. Call this from that event. */
export function unlock() {
  if (!ctx) {
    ctx = new AudioContext()
    out = ctx.createGain()
    out.gain.value = 0.5
    out.connect(ctx.destination)
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate)
    const d = noise.getChannelData(0)
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (Math.random() < 0.03 ? 1 : 0.3) // the rare peaks crackle like paper
  }
  return ctx.resume()
}

function rustle(type, from, to, attack, length, volume) {
  const t = ctx.currentTime, src = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), gain = ctx.createGain()
  src.buffer = noise
  src.loop = true
  filter.type = type
  filter.frequency.setValueAtTime(from, t)
  filter.frequency.exponentialRampToValueAtTime(to, t + length)
  gain.gain.setValueAtTime(0.0001, t)
  gain.gain.exponentialRampToValueAtTime(volume, t + attack)
  gain.gain.exponentialRampToValueAtTime(0.0001, t + length)
  src.connect(filter).connect(gain).connect(out)
  src.start(t, Math.random())
  src.stop(t + length)
}
const slide = () => rustle('bandpass', 900, 2600, 0.2, 0.6, 0.5)
const snap = volume => {
  rustle('highpass', 2600, 1800, 0.002, 0.05, volume * 0.8)
  rustle('lowpass', 420, 140, 0.004, 0.13, volume * 2.5)
}

// Where each part of the "Fold" clip in blender/build.py moves or closes: walls, back, bottom flaps, bottom lid, top flaps, top lid.
const FOLDS = [[0.01, slide], [0.33, () => snap(0.6)], [0.45, () => snap(0.7)], [0.59, () => snap(0.4)], [0.69, () => snap(0.8)], [0.72, slide], [0.87, () => snap(0.4)], [0.98, () => snap(1)]]

/** Plays every fold the clip passed while moving from `a` to `b` (0-1). Opening the box is one slide. */
export function foldSound(a, b) {
  if (ctx?.state !== 'running') return
  if (b < a) { if (a === 1) slide(); return }
  for (const [at, play] of FOLDS) if (a < at && b >= at) play()
}
