import { launch } from './browser.mjs'
import { writeFileSync, mkdirSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
const [name = 'tests/preview', width = '640', rate = '15', n = '1', start = '0', finish = '11.5'] =
  process.argv.slice(2)
const w = Number(width),
  h = (w * 9) / 16,
  fps = Number(rate),
  samples = Number(n),
  first = Math.round(+start * fps),
  end = Math.round(+finish * fps)
mkdirSync('tests', { recursive: true })
mkdirSync('out', { recursive: true })
const stills = new Map([
  [0, 'dawn'],
  [123, 'draw'],
  [304, 'shatter'],
  [676, 'ignition'],
])
let t0 = Date.now(),
  elapsed = () => ((Date.now() - t0) / 1000).toFixed(2)
const browser = await launch()
try {
  const page = await browser.newPage()
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: w / 1920 })
  let fail = null
  page.on('pageerror', (e) => {
    fail = e
    console.error(e)
  })
  page.on('console', (m) => {
    if (m.type() === 'error') fail = new Error(m.text())
    if (!m.text().includes('ReadPixels')) console.log(m.text().slice(0, 1250))
  })
  await page.goto('file://' + process.cwd() + '/index.html?capture')
  const enc = spawn(
    '/opt/homebrew/bin/ffmpeg',
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-f',
      'image2pipe',
      '-vcodec',
      w < 1280 ? 'mjpeg' : 'png',
      '-framerate',
      rate,
      '-i',
      '-',
      '-vf',
      'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
      '-an',
      '-c:v',
      'libx264',
      '-preset',
      w < 1280 ? 'veryfast' : 'medium',
      '-crf',
      '16',
      '-colorspace',
      'bt709',
      '-color_primaries',
      'bt709',
      '-color_trc',
      'bt709',
      '-movflags',
      '+faststart',
      name + '.mp4',
    ],
    { stdio: ['pipe', 'ignore', 'inherit'] },
  )
  let done = once(enc, 'close')
  try {
    for (let i = first; i < end; i++) {
      let t = i / fps
      let data = await page.evaluate(({ w, h, t, samples }) => window.capture(w, h, t, samples), {
        w,
        h,
        t,
        samples,
      })
      if (fail) throw fail
      let buf = data
        ? Buffer.from(data, 'base64')
        : await page.screenshot(
            w < 1280 ? { type: 'jpeg', quality: 96 } : { type: 'png', optimizeForSpeed: true },
          )
      if (name === 'out/ronin-silent' && stills.has(i)) writeFileSync('out/' + stills.get(i) + '.png', buf)
      if (!enc.stdin.write(buf)) await once(enc.stdin, 'drain')
      if ((i - first) % fps === 0) console.log(i, t, elapsed(), 's', buf.length)
    }
  } finally {
    enc.stdin.end()
  }
  const [code] = await done
  if (code) throw Error('ffmpeg ' + code)
  console.log('Elapsed', elapsed())
  writeFileSync(
    name === 'out/ronin-silent' ? 'tests/capture.json' : name + '.json',
    JSON.stringify({ seconds: +elapsed(), w, h, fps, samples, first, end }, null, 2),
  )
} finally {
  await browser.close()
}
