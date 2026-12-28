// Run: npm test. Fails if a project points at a missing image, or the GLB lost a model or clip.
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'

for (const p of JSON.parse(readFileSync('src/projects.json', 'utf8'))) {
  assert.equal(p.images.length, p.captions.length, `${p.title}: one caption per image`)
  for (const id of [p.cover, ...p.images]) assert(existsSync(`public/img/${id}.webp`), `${p.title}: image ${id} is missing`)
}
const glb = readFileSync('public/models/objects.glb')
const gltf = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)))
const names = gltf.nodes.map(n => n.name), clips = gltf.animations.map(a => a.name)
for (const n of ['Box', 'Book', 'Bag', 'Calendar', 'Sketch', 'Gate', 'Phone', 'Monitor', 'Desk']) assert(names.includes(n), `model ${n} is missing`)
for (const c of ['Fold', 'Open', 'Boot', 'Flip', 'Spin']) assert(clips.includes(c), `clip ${c} is missing`)
const cv = readFileSync('index.html', 'utf8').match(/href="\.\/([^"]+\.pdf)"/)
assert(cv && existsSync(`public/${cv[1]}`), 'the CV button points at a missing PDF')
console.log('ok')
