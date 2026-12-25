import puppeteer from 'puppeteer-core'
import fs from 'node:fs'
import { createServer } from 'node:http'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import path from 'node:path'
const [name = 'draft', size = '640', rate = '12', from = '0', to = '18', ss = '1', samples = '1'] =
  process.argv.slice(2)
const width = +size,
  height = (width * 9) / 16,
  fps = +rate,
  final = name === 'river',
  dir = final ? 'out' : 'work'
if (!from.includes(',') && (width % 2 || height % 2))
  throw Error('Choose a width divisible by 32 for yuv420p')
const t = performance.now()
const frames = from.includes(',') ? from.split(',').map(Number) : null
// Serve only this project to the local headless browser for the life of the capture.
const server = createServer((req, res) => {
  const file = path.resolve('.' + req.url.split('?')[0])
  if (
    !file.startsWith(process.cwd() + '/') ||
    !['.js', '.html', '.png'].includes(path.extname(file)) ||
    !fs.existsSync(file) ||
    fs.statSync(file).isDirectory()
  ) {
    res.writeHead(404).end()
    return
  }
  res.writeHead(200, {
    'Content-Type': file.endsWith('.html')
      ? 'text/html'
      : file.endsWith('.png')
        ? 'image/png'
        : 'application/javascript',
    'Cache-Control': 'no-cache',
  })
  fs.createReadStream(file).pipe(res)
})
server.listen(0, '127.0.0.1')
await once(server, 'listening')
const chrome = await puppeteer.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  userDataDir: path.resolve('work/browser-' + name),
  args: [
    '--enable-gpu',
    '--use-angle=metal',
    '--ignore-gpu-blocklist',
    '--disable-background-networking',
    '--no-default-browser-check',
    '--no-first-run',
    '--disable-sync',
    '--disable-dev-shm-usage',
    '--disable-breakpad',
    '--disable-gpu-watchdog',
    '--disable-renderer-backgrounding',
  ],
})
try {
  const p = await chrome.newPage()
  p.on('console', (msg) => {
    if (!msg.text().includes('favicon')) console.log(msg.text())
  })
  p.on('pageerror', (err) => console.error(err))
  await p.goto(
    'http://127.0.0.1:' + server.address().port + '/index.html?width=' + width * ss + '&samples=' + samples,
  )
  await p.waitForFunction('window.draw', { timeout: 30000 })
  const enc = frames
    ? null
    : spawn(
        'ffmpeg',
        [
          '-hide_banner',
          '-loglevel',
          'error',
          '-y',
          '-f',
          'image2pipe',
          '-framerate',
          rate,
          '-i',
          'pipe:0',
          '-vf',
          'scale=' + width + ':' + height + ':flags=lanczos:out_color_matrix=bt709,format=yuv420p',
          '-an',
          '-c:v',
          'libx264',
          '-preset',
          final ? 'medium' : 'veryfast',
          '-crf',
          final ? '16' : '18',
          '-colorspace',
          'bt709',
          '-color_primaries',
          'bt709',
          '-color_trc',
          'bt709',
          '-movflags',
          '+faststart',
          dir + '/' + name + '.mp4',
        ],
        { stdio: ['pipe', 'inherit', 'inherit'] },
      )
  const start = performance.now(),
    n = frames ? frames.length : Math.round((to - from) * fps)
  for (let i = 0; i < n; i++) {
    const time = frames ? frames[i] : +from + i / fps
    const data = await p.evaluate(
      ({ time, png }) => {
        window.draw(time)
        const canvas = document.querySelector('canvas')
        const gl = canvas.getContext('webgl2')
        if (gl.isContextLost()) throw Error('WebGL context lost')
        return canvas.toDataURL(png ? 'image/png' : 'image/jpeg', 1).split(',')[1]
      },
      { time, png: !!frames || final || name === 'lossless' },
    )
    const frame = Buffer.from(data, 'base64')
    if (frames) fs.writeFileSync(dir + '/' + name + '-' + time + '.png', frame)
    else if (!enc.stdin.write(frame)) await once(enc.stdin, 'drain')
    if (i % 30 === 0 || i === n - 1)
      console.log(
        i + 1,
        n,
        ((performance.now() - start) * 0.001).toFixed(2) + 's',
        (((i + 1) * 1000) / (performance.now() - start)).toFixed(2) + ' fps',
      )
  }
  if (enc) {
    enc.stdin.end()
    const [status] = await once(enc, 'exit')
    if (status) throw Error('ffmpeg failed ' + status)
  }

  const log = {
    name,
    width,
    height,
    fps,
    n,
    ss: +ss,
    samples: +samples,
    elapsed: (performance.now() - t) / 1000,
    finish: new Date().toISOString(),
  }
  console.log(log)
  fs.writeFileSync('work/' + name + '-timing.json', JSON.stringify(log, null, 2))
} finally {
  await chrome.close()
  server.close()
}
