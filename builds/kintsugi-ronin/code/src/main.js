import {
  createIcons,
  Film,
  Orbit,
  Maximize,
  Minimize,
  RotateCcw,
  UnfoldHorizontal,
  Play,
  Pause,
  createElement,
} from 'lucide'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { size, frame, shot, camera, renderer } from './render.js'
import { s, mix, sin, cos, pi, V, cl, bell } from './core.js'
import { shardCount } from './fracture.js'
console.log('Shards', shardCount)
createIcons({ icons: { Film, Orbit, Maximize, RotateCcw, UnfoldHorizontal, Pause } })
const $ = (id) => document.getElementById(id),
  canvas = $('stage'),
  body = document.body,
  looks = ['beauty', 'wire', 'gold', 'clay'].map($),
  offline = location.search.includes('capture'),
  duration = 11.5,
  demoEnd = 19.5,
  lastLife = duration - 0.945 * 4.52
const controls = new OrbitControls(camera, canvas)
controls.minDistance = 1.1
controls.maxDistance = 14
controls.minPolarAngle = 0.31
controls.maxPolarAngle = 1.693
controls.enableDamping = true
controls.dampingFactor = 0.106
controls.rotateSpeed = 0.72
controls.enabled = false
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
let playing = !reduce,
  t = 0,
  mode = 0,
  explore = false,
  clock = 0,
  origin = -5,
  redraw = true
function setPlay(v) {
  playing = v
  $('play').replaceChildren(createElement(v ? Pause : Play))
  $('play').setAttribute('aria-label', v ? 'Pause' : 'Play')
}
function select(i) {
  mode = i
  looks.forEach((b, j) => b.setAttribute('aria-pressed', j === i))
  redraw = true
}
looks.forEach((b, i) => (b.onclick = () => select(i)))
let manual = null
function indicate(f) {
  let amount = Math.round(cl(f) * 100)
  $('amount').value = amount
  $('amountText').textContent = amount + '%'
  $('amount').style.setProperty('--held', amount + '%')
}
$('amount').oninput = (e) => {
  manual = +e.target.value / 100
  origin = -5
  $('shatter').disabled = false
}
function reset() {
  origin = -5
  manual = null
  if (explore) {
    camera.position.set(1.13, 1.84, 6.99)
    controls.target.set(0, 1.915, 0)
    controls.update()
  } else t = 0
  redraw = true
}
function setMode(v) {
  if (explore === v) return
  explore = v
  controls.enabled = v && !offline
  body.classList.toggle('exploring', v)
  $('film').setAttribute('aria-pressed', !v)
  $('explore').setAttribute('aria-pressed', v)
  origin = -5
  clock = 0
  $('shatter').disabled = false
  if (v && !offline) reset()
  redraw = true
}
$('film').onclick = () => setMode(false)
$('explore').onclick = () => setMode(true)
$('play').onclick = () => {
  if (t >= duration) t = 0
  setPlay(!playing)
}
$('reset').onclick = reset
$('seek').oninput = (e) => {
  t = +e.target.value / 60
  setPlay(false)
  redraw = true
}
$('shatter').onclick = () => {
  manual = null
  origin = clock
  $('shatter').disabled = true
}
$('expand').onclick = async () => {
  if (document.fullscreenElement) await document.exitFullscreen()
  else await document.documentElement.requestFullscreen()
}
document.addEventListener('fullscreenchange', () => {
  let full = !!document.fullscreenElement
  $('expand').replaceChildren(createElement(full ? Minimize : Maximize))
  $('expand').title = full ? 'Exit full screen' : 'Full screen'
  $('expand').setAttribute('aria-label', $('expand').title)
})
addEventListener('keydown', (e) => {
  if (e.target.matches('button,input,select')) return
  if (e.code === 'Space') {
    e.preventDefault()
    $(explore ? 'shatter' : 'play').click()
  }
  if (e.code === 'KeyR') reset()
  if (e.key >= '1' && e.key <= '4') select(+e.key - 1)
})
function showTime() {
  let f = Math.round(t * 60)
  $('seek').value = f
  $('seek').style.setProperty('--progress', (t / duration) * 100 + '%')
  $('clock').textContent = [Math.floor(f / 60), f % 60].map((k) => String(k).padStart(2, '0')).join(':')
}
function liveMotion(elapsed, start) {
  let u = elapsed - start
  let burst = (1 - (1 - s(0.015, 0.87, u)) ** 2.25) * (1 - s(1.24, 2.04, u) ** 2)
  return {
    burst,
    life: lastLife + elapsed,
    heat: 0.84 + bell(2.04, 0.165, u) * 1.48,
    flash: bell(0.12, 0.068, u) * 0.27 + bell(2.04, 0.123, u) * 0.52,
    gust: 0.23 + 0.62 * burst,
  }
}
let prev = 0
function animate(now) {
  let dt = prev ? Math.min((now - prev) * 0.001, 0.1) : 0
  prev = now
  let aspect = canvas.clientWidth / canvas.clientHeight,
    fit = Math.min(devicePixelRatio, 1920 / canvas.clientWidth, 1280 / canvas.clientHeight)
  size(Math.round(canvas.clientWidth * fit), Math.round(canvas.clientHeight * fit))
  if (explore) {
    clock += dt
    controls.update()
    if (clock - origin > 2.12) $('shatter').disabled = false
    let motion = liveMotion(clock, origin)
    if (manual !== null) motion.burst = manual
    indicate(motion.burst)
    if (reduce && !$('shatter').disabled) motion.life = lastLife
    let cam = [0, 0, controls.target.y]
    cam.free = true
    frame(duration, cam, mode, [0, 0], {
      ...motion,
      aspect,
      focus: camera.position.distanceTo(controls.target),
    })
  } else if (playing || redraw) {
    if (playing) {
      t = Math.min(duration, t + dt * Number($('speed').value))
      if (t === duration) setPlay(false)
    }
    showTime()
    let view = shot(t)
    view[1] *= Math.max(1, 1.12 / aspect)
    frame(t, view, mode, [0, 0], { aspect })
  }
  redraw = false
  requestAnimationFrame(animate)
}
addEventListener('resize', () => (redraw = true))
if (!offline) {
  setPlay(playing)
  requestAnimationFrame(animate)
} else body.classList.add('offline')
function centre(b, dx = 0, dy = 0) {
  let a = b.getBoundingClientRect()
  return [a.left + a.width * 0.5 + dx, a.top + a.height * 0.5 + dy]
}
const clicks = [13.84, 14.61, 15.39, 16.18, 17.04],
  dest = [$('wire'), $('gold'), $('clay'), $('beauty'), $('shatter')]
function cursor(t) {
  let root = $('pointer'),
    W = innerWidth,
    H = innerHeight
  let pos = [
    [11.95, W * 0.71, H * 0.76],
    [12.35, W * 0.584, H * 0.54],
    [12.43, W * 0.58, H * 0.534],
    [12.98, W * 0.376, H * 0.472],
    [13.17, W * 0.419, H * 0.486],
    [13.24, W * 0.419, H * 0.486],
  ]
  for (let i = 0; i < 5; i++) {
    let at = clicks[i],
      q = centre(dest[i], i % 2 === 0 ? 4 : -6, i % 2 ? 1 : -2)
    pos.push([at - 0.068, ...q], [at + 0.142, q[0] + 2, q[1] + 1])
  }
  pos.push([17.69, W * 0.819, H * 0.74], [18.79, W * 0.838, H * 0.753], [19.6, W * 0.843, H * 0.757])
  let i = 1
  while (i < pos.length - 1 && t > pos[i][0]) i++
  let a = pos[i - 1],
    b = pos[i],
    u = s(a[0], b[0], t)
  let x = mix(a[1], b[1], u),
    y = mix(a[2], b[2], u) - sin(pi * u) * Math.min(83, 0.116 * Math.abs(a[1] - b[1]))
  let click = Math.min(...clicks.filter((c) => c <= t).map((c) => t - c)),
    drag = t >= 12.4 && t < 13.19
  root.style.cssText =
    'display:block;left:' + (x - 3) + 'px;top:' + (y - 3) + 'px;opacity:' + s(11.9, 12.12, t)
  root.querySelector('svg').style.transform =
    'scale(' + (drag ? 0.84 : 1 - 0.23 * bell(0.053, 0.056, click)) + ')'
  let pulse = cl(click / 0.31)
  root.firstElementChild.style.cssText =
    'opacity:' + (drag ? 0.65 : 1 - pulse) + ';transform:scale(' + (drag ? 0.76 : 0.36 + 1.39 * pulse) + ')'
  dest.forEach((e, j) => {
    let a = e.getBoundingClientRect()
    e.classList.toggle('over', x > a.left && x < a.right && y > a.top && y < a.bottom)
    e.classList.toggle('down', t >= clicks[j] && t < clicks[j] + 0.096)
  })
}
function interfaceAt(time) {
  let open = 1 - Math.pow(1 - s(11.5, 12.25, time), 1.79)
  indicate(liveMotion(time - duration, 17.04 - duration).burst)
  body.style.setProperty('--reveal', s(11.69, 12.27, time))
  body.style.setProperty('--open', open)
  setMode(true)
  $('shatter').disabled = time >= 17.13 && time < 19.17
  let which = clicks.filter((v) => time >= v).length
  select([0, 1, 2, 3, 0, 0][which])
  cursor(time)
}
function demo(time, aspect) {
  let v = time - duration,
    m = s(11.5, 12.37, time),
    d = s(12.41, 12.98, time),
    ease = s(12.98, 13.19, time),
    coast = s(13.13, 17, time),
    scat = s(17.02, 17.88, time)
  let cam = shot(duration)
  cam[0] +=
    -0.083 * m + 1.211 * d - 0.196 * ease - 1.304 * coast + 0.098 * scat + 0.216 * s(17.7, 19.415, time)
  cam[1] += 2.73 * m - 0.74 * coast + 2.86 * scat - 0.59 * s(18.64, 19.5, time)
  cam[2] -= 0.57 * m + 0.31 * scat
  cam[3] += 0.56 * d - 0.21 * ease - 0.95 * coast + 0.23 * scat
  return { cam, opt: { ...liveMotion(v, 17.04 - duration), aspect } }
}
const halton = (n, b) => {
  let p = 1,
    x = 0
  while (n) {
    p /= b
    x += p * (n % b)
    n = Math.floor(n / b)
  }
  return x
}
window.draw = (w, h, t, cam, m = 0) => {
  size(w, h)
  frame(t, cam || shot(t), m)
  return canvas.toDataURL('image/jpeg', 0.962).split(',')[1]
}
window.capture = async (w, h, time, samples) => {
  await document.fonts.ready
  size(w, h)
  let ui = time >= duration
  if (ui) interfaceAt(time)
  let aspect = ui ? canvas.clientWidth / canvas.clientHeight : w / h
  for (let j = 0; j < samples; j++) {
    let x = time + (((j + 0.5) / samples - 0.5) * 0.57) / 60
    let delta = samples === 1 ? [0, 0] : [halton(j + 1, 2) - 0.5, halton(j + 1, 3) - 0.5]
    if (ui) {
      let { cam, opt } = demo(x, aspect)
      frame(duration, cam, mode, delta, opt, j, samples)
    } else frame(Math.max(0, x), shot(x), 0, delta, {}, j, samples)
  }
  if (ui) return null
  return canvas.toDataURL(w < 1280 ? 'image/jpeg' : 'image/png', 0.96).split(',')[1]
}
