// A real recording of a paper map being folded: "Road map #1" by Joseph Sardin, BigSoundBank.com, CC0.
let ctx, paper, playing

/** Browsers keep audio off until the visitor taps or presses a key. Call this from that event. */
export async function unlock() {
  if (!ctx) {
    ctx = new AudioContext()
    fetch('./sound/paper.mp3').then(r => r.arrayBuffer()).then(b => ctx.decodeAudioData(b)).then(b => { paper = b }).catch(() => { /* no recording, stay silent */ })
  }
  return ctx.resume()
}

/** Call on every step of the fold: the paper rustles while the box moves and fades out once it stops. */
export function foldSound(a, b) {
  if (a === b || !paper || ctx.state !== 'running') return
  const t = ctx.currentTime
  if (!playing) {
    const src = ctx.createBufferSource(), gain = ctx.createGain()
    src.buffer = paper
    gain.gain.setValueAtTime(0, t)
    src.connect(gain).connect(ctx.destination)
    src.onended = () => { playing = null }
    src.start(t)
    playing = { src, gain }
  }
  const { src, gain } = playing
  gain.gain.cancelScheduledValues(t)
  gain.gain.setTargetAtTime(1, t, 0.04)
  gain.gain.setTargetAtTime(0, t + 0.15, 0.1)
  src.stop(t + 0.7)
}
