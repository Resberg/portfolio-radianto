import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'

const VIEW = 10 // world units that fit the canvas height at z = 0
const FOV = 28
const GLB_BYTES = 2.16e6 // unpacked size: content-length is the gzipped one, which put the counter at 90% halfway
const NET = { w: 3.44, h: 3.45, x: -1.02 } // flat dieline: size and horizontal center, in Blender units
const { clamp, lerp, smoothstep } = THREE.MathUtils

// Resting pose per model. `at` is the clip position (0-1) used to measure it, `open` a wider position a project slot must also fit.
const POSES = {
  Box: { yaw: -0.5, at: 1 }, Book: { yaw: 0.3, open: 1 }, Bag: { yaw: -0.4 },
  Calendar: { yaw: 0.35 }, Sketch: { yaw: -0.3 },
  Gate: { yaw: -0.3, turn: 1.2 }, Phone: { yaw: -0.22, turn: 1 }, Bottle: { yaw: 0.35, at: 1, turn: 1.4 },
}

/** Draws Blender models over the page. Every model follows the box of the DOM element (slot) it belongs to. */
export async function createStage(canvas, { reduced, onProgress }) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.shadowMap.enabled = innerWidth > 820
  const scene = new THREE.Scene()
  const pmrem = new THREE.PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
  scene.environmentIntensity = 0.55
  pmrem.dispose()
  const sun = new THREE.DirectionalLight('#fff4e0', 1.9)
  sun.position.set(-5, 8, 12)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.0004
  sun.shadow.normalBias = 0.02
  Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 7, bottom: -7, far: 40 })
  scene.add(sun)
  const camera = new THREE.PerspectiveCamera(FOV, 1, 1, 60)
  camera.position.z = VIEW / 2 / Math.tan(THREE.MathUtils.degToRad(FOV / 2))

  const gltf = await new GLTFLoader().loadAsync('./models/objects.glb', e => onProgress(clamp(e.loaded / GLB_BYTES, 0, 1)))
  gltf.scene.traverse(o => {
    if (!o.isMesh) return
    o.receiveShadow = true
    o.castShadow = !o.material.transparent // clear glass would black out what is inside
    if (o.material.map) o.material.map.anisotropy = 8 // keeps small type sharp at an angle
    if (o.material.alphaTest) o.material.alphaToCoverage = true // smooth window edges
  })
  const clips = {
    Box: THREE.AnimationClip.findByName(gltf.animations, 'Fold'),
    Book: THREE.AnimationClip.findByName(gltf.animations, 'Open'),
    Bottle: THREE.AnimationClip.findByName(gltf.animations, 'Fill'),
    Calendar: THREE.AnimationClip.findByName(gltf.animations, 'Flip'),
    Gate: THREE.AnimationClip.findByName(gltf.animations, 'Spin'),
  }

  const actors = []
  const pointer = { x: 0, y: 0, sx: 0, sy: 0 }
  addEventListener('pointermove', e => { pointer.x = e.clientX / innerWidth * 2 - 1; pointer.y = e.clientY / innerHeight * 2 - 1 }, { passive: true })

  function add(slot, { kind }) {
    const name = slot.dataset.model
    const model = gltf.scene.getObjectByName(name).clone(true)
    const pose = POSES[name]
    let seek = () => {}
    if (clips[name]) {
      const mixer = new THREE.AnimationMixer(model)
      mixer.clipAction(clips[name]).play()
      let last = -1
      // Stop just short of the end: at exactly `duration` a looping action wraps to frame 0.
      seek = p => { if (p !== last) mixer.setTime(clamp(p, 0, 0.9999) * clips[name].duration); last = p }
    }
    let open = null
    if (pose.open && kind === 'project') { seek(pose.open); open = new THREE.Box3().setFromObject(model).getSize(new THREE.Vector3()) }
    seek(pose.at ?? 0)
    const bounds = new THREE.Box3().setFromObject(model)
    const size = bounds.getSize(new THREE.Vector3())
    const holder = new THREE.Group().add(model)
    holder.position.copy(bounds.getCenter(new THREE.Vector3())).negate()
    const group = new THREE.Group().add(holder)
    scene.add(group)
    const actor = { slot, name, kind, group, holder, center: holder.position.clone(), size, open, seek, pose, seed: actors.length * 1.7, spin: 0, spinV: 0, k: 1, from: null, clip: null }
    const screen = slot.querySelector('.screen')
    if (screen) { // the page draws this screen, so it shows at full brightness
      const map = new THREE.CanvasTexture(screen)
      map.colorSpace = THREE.SRGBColorSpace
      map.flipY = false
      map.anisotropy = 8
      model.getObjectByName('Phone_screen').traverse(o => { if (o.material?.name === 'phone_screen') o.material = new THREE.MeshBasicMaterial({ map, toneMapped: false }) })
      actor.screen = { map, canvas: screen, version: -1 }
    } else if (kind === 'project') {
      slot.addEventListener('pointerdown', e => {
        let x = e.clientX
        const move = m => { actor.spinV = (m.clientX - x) * 0.012; actor.spin += actor.spinV; x = m.clientX }
        const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); actor.held = false }
        actor.held = true
        addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up)
      })
    }
    actors.push(actor)
    return actor
  }

  let w = 0, h = 0
  function resize() {
    if (canvas.clientWidth === w && canvas.clientHeight === h) return
    w = canvas.clientWidth; h = canvas.clientHeight
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
  }

  function render(time) {
    resize()
    const unit = VIEW / h
    pointer.sx = lerp(pointer.sx, reduced ? 0 : pointer.x, 0.06)
    pointer.sy = lerp(pointer.sy, reduced ? 0 : pointer.y, 0.06)
    for (const a of actors) {
      const r = a.slot.getBoundingClientRect()
      const margin = r.height * 0.4
      a.group.visible = a.k > 0 && r.width > 0 && r.bottom > -margin && r.top < h + margin
      if (!a.group.visible) continue
      const p = (h - (r.top + r.height / 2)) / h // 0 at the bottom edge of the screen, 1 at the top
      let x = r.left + r.width / 2, y = r.top + r.height / 2
      let s = Math.min(r.width / a.size.x, r.height / a.size.y)
      let yaw = a.pose.yaw, pitch = a.pose.pitch ?? 0.06, roll = 0, clip = a.pose.at ?? 0

      if (a.kind === 'project') {
        s *= 0.86
        clip = smoothstep(p, 0.12, 0.5)
        if (a.open) s = lerp(s, Math.min(r.width / a.open.x, r.height / a.open.y) * 0.92, clip)
        if (!reduced) yaw += (0.5 - p) * (a.pose.turn ?? 2.2)
        if (!a.held) { a.spin += a.spinV; a.spinV *= 0.94; a.spin *= 0.985 }
        yaw += a.spin + pointer.sx * 0.2
      } else if (a.kind === 'unfold') {
        clip = 1 - smoothstep(p, 0.05, 0.48)
        yaw *= clip
        s = lerp(Math.min(r.width / NET.w, r.height / NET.h), s * 0.86, clip)
        a.holder.position.copy(a.center).multiplyScalar(clip).setX(lerp(-NET.x, a.center.x, clip))
      } else {
        roll = Math.sin(a.seed * 3) * 0.16
        yaw += pointer.sx * 0.35
        x += pointer.sx * (10 + a.seed * 2); y += pointer.sy * (8 + a.seed)
      }
      if (!reduced) {
        y += Math.sin(time * 1.1 + a.seed) * r.height * 0.02
        yaw += Math.sin(time * 0.7 + a.seed) * 0.09
      }
      pitch += pointer.sy * 0.12

      if (a.from) { // intro: travel from the carton to the slot
        const k = a.k
        x = lerp(a.from.x, x, k); y = lerp(a.from.y, y, k) - Math.sin(Math.min(k, 1) * Math.PI) * h * 0.12
        s = lerp(a.from.s, s, k)
        if (a.from.flat) { // turn as it folds, so the sides and lids are seen closing
          const fold = smoothstep(a.clip, 0, 0.5)
          yaw *= Math.max(k, fold); pitch = lerp(0.42 * fold, pitch, k)
        } else { yaw += (1 - k) * 5; pitch *= Math.min(k, 1) }
        roll *= k
      }
      if (a.name === 'Gate') clip = reduced ? 0 : time * 0.7 % 1 // propeller
      if (a.screen && a.screen.version !== a.screen.canvas.version) { a.screen.version = a.screen.canvas.version; a.screen.map.needsUpdate = true }
      a.seek(a.clip ?? clip)
      // The dieline is drawn around the front panel, so un-center it while it lies flat.
      if (a.from?.flat) a.holder.position.copy(a.center).multiplyScalar(clamp(a.k, 0, 1))
      a.group.position.set((x - w / 2) * unit, (h / 2 - y) * unit, a.from?.z ? a.from.z * (1 - Math.min(a.k, 1)) : 0)
      a.group.scale.setScalar(Math.max(s, 0.001) * unit)
      a.group.rotation.set(pitch, yaw, roll)
    }
    renderer.render(scene, camera)
  }

  // Compile shaders and upload textures while the loader still covers the page.
  resize()
  await renderer.compileAsync(gltf.scene, camera, scene)
  return { add, render, actors }
}
