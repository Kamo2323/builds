import { T, V, group, mesh, plane, gates, state, noiseTexture, shader, screenVS } from './common.js'
import { backdrop } from './landscape.js'
import { river } from './water.js'
import { banks } from './banks.js'
import { canoe } from './canoe.js'
import { effects, processFilm } from './effects.js'
export async function setup(w, samples = 1) {
  const h = Math.round((w * 9) / 16)
  const renderer = new T.WebGLRenderer({
    alpha: false,
    antialias: false,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  })
  document.body.append(renderer.domElement)
  renderer.setSize(w, h, false)
  renderer.autoClear = false
  const gl = renderer.getContext(),
    gpu = gl.getExtension('WEBGL_debug_renderer_info')
  console.log(gpu ? gl.getParameter(gpu.UNMASKED_RENDERER_WEBGL) : 'WebGL2')
  const tex = {},
    loader = new T.TextureLoader()
  await Promise.all(
    [
      'canal',
      'jungle',
      'spring',
      'valley',
      'spray',
      'leaf',
      'bloom',
      'liana',
      'snake',
      'bridge',
      'stones',
      'boat',
      'skiff',
      'red',
      'wave',
      'cascade',
      'quay',
      'island',
      'tree',
    ].map(async (name) => {
      const t = await loader.loadAsync('./art/' + name + '.png')
      tex[name] = t
      t.anisotropy = 4
    }),
  )
  const cam = new T.PerspectiveCamera(55, w / h, 0.032, 200)
  const full = new T.WebGLRenderTarget(w, h, {
    samples: w <= 2000 ? 4 : 2,
    generateMipmaps: true,
    minFilter: T.LinearMipmapLinearFilter,
  })
  full.depthTexture = new T.DepthTexture(w, h)
  const reflection = new T.WebGLRenderTarget(Math.floor(w * 0.68), Math.floor(h * 0.68))
  const scene = new T.Scene(),
    content = group(scene),
    shore = group(content),
    surface = group(scene),
    film = new T.Scene()
  const u = Object.fromEntries(
    Object.entries({
      ...tex,
      t: 0,
      d: 0,
      rapid: 0,
      fall: 0,
      air: 0,
      crash: 0,
      hit: 0,
      flip: 1,
      inverseCraft: new T.Matrix4(),
      vf: 0.5,
      orient: new T.Matrix3(),
      boatX: 0,
      paddle: V(),
      res: new T.Vector2(w, h),
      eye: V(),
      gates: new T.Vector4(...gates),
      noiseMap: noiseTexture(),
      mirror: reflection.texture,
      frame: full.texture,
      depthMap: full.depthTexture,
    }).map(([k, value]) => [k, { value }]),
  )
  backdrop(scene, u)
  const update = [
    banks(shore, u, tex),
    river(surface, u),
    canoe(surface, u),
    effects(surface, u, tex),
    processFilm(film, u),
  ]
  const accumulated = new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, depthBuffer: false })
  const resolve = new T.Scene()
  const present = mesh(
    resolve,
    plane,
    shader(
      { source: { value: accumulated.texture } },
      screenVS,
      `
 varying vec2 vUv;
 uniform sampler2D source;
 void main(){
   vec3 col=texture2D(source,vUv).rgb;
   gl_FragColor=vec4(sqrt(max(col,vec3(0.))),1.);
 }`,
      { depthTest: false, depthWrite: false },
    ),
  )
  present.frustumCulled = false
  // Add the square of each exposure to a half float target. Resolve once per output frame.
  if (samples > 1) {
    const composite = film.children[0].material
    composite.blending = T.AdditiveBlending
    composite.transparent = true
    composite.forceSinglePass = true
    composite.defines = { TEMPORAL: samples + '.0' }
  }
  function sample(t, i) {
    const s = state(t)
    for (let k of ['t', 'd', 'rapid', 'fall', 'air', 'crash', 'eye', 'hit']) u[k].value = s[k]
    if (samples > 1)
      cam.setViewOffset(w, h, ((i * 0.754877666 + 0.5) % 1) - 0.5, ((i * 0.569840296 + 0.5) % 1) - 0.5, w, h)
    cam.fov = s.fov
    cam.updateProjectionMatrix()
    cam.position.copy(s.eye)
    cam.rotation.set(s.pitch, -s.yaw, s.roll, 'YXZ')
    cam.updateMatrixWorld()
    u.orient.value.setFromMatrix4(cam.matrixWorld)
    u.vf.value = Math.tan((s.fov * Math.PI) / 360)
    for (let f of update) f(s)
    // The mirror excludes the water and the camera rig. Invert the sky ray with the banks.
    if (t < 16.15) {
      u.flip.value = -1
      content.scale.y = -1
      surface.visible = false
      renderer.setRenderTarget(reflection)
      renderer.clear()
      renderer.render(scene, cam)
    }
    u.flip.value = 1
    content.scale.y = 1
    surface.visible = true
    renderer.setRenderTarget(full)
    renderer.clear()
    renderer.render(scene, cam)
    renderer.setRenderTarget(samples > 1 ? accumulated : null)
    if (i === 0) renderer.clear()
    renderer.render(film, cam)
  }
  return function draw(t) {
    if (t >= 17.8) {
      renderer.setRenderTarget(null)
      renderer.clear()
      return
    }
    for (let i = 0; i < samples; i++) {
      const offset = (((i + 0.5) / samples - 0.5) * (t > 2.91 && t < 3.12 ? 0.29 : 0.49)) / 60
      sample(Math.max(0, t + offset), i)
    }
    if (samples > 1) {
      renderer.setRenderTarget(null)
      renderer.clear()
      renderer.render(resolve, cam)
    }
  }
}
