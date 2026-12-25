import { spawn } from 'node:child_process'
import { once } from 'node:events'
import path from 'node:path'
import fs from 'node:fs'
import { pathToFileURL } from 'node:url'
import puppeteer from 'puppeteer-core'
import sharp from 'sharp'

// Decode the complete movie, including the tail. Each pixel here represents
// an area of the master, so compression noise has little effect on the check.
const child = spawn(
  'ffmpeg',
  ['-v', 'error', '-i', 'out/river.mp4', '-vf', 'scale=96:54,format=gray', '-f', 'rawvideo', '-'],
  { stdio: ['ignore', 'pipe', 'inherit'] },
)
const chunks = []
child.stdout.on('data', (data) => chunks.push(data))
const [exit] = await once(child, 'close')
if (exit) throw Error('Decode failed')
const all = Buffer.concat(chunks),
  stride = 96 * 54
const count = all.length / stride
const black = [],
  duplicates = [],
  movement = []
for (let f = 0; f < count; f++) {
  const a = all.subarray(f * stride, (f + 1) * stride),
    b = all.subarray((f - 1) * stride, f * stride)
  if (Math.max(...a) < 3) black.push(f)
  if (f > 0 && f < 1068) {
    if (a.equals(b)) duplicates.push(f)
    let step = 0
    for (let i = 0; i < stride; i++) step += Math.abs(a[i] - b[i])
    movement.push([f, step / stride])
  }
}
if (count !== 1080 || black[0] !== 1068 || black.length !== 12)
  throw Error('Unexpected cut ' + JSON.stringify(black))
const stills = []
for (const sec of [1, 4, 7, 12, 16]) {
  const file = 'out/still-' + String(sec).padStart(2, '0') + '.png'
  let { width, height } = await sharp(file).metadata()
  if (width !== 1920 || height !== 1080) throw Error(file)
  stills.push([file, sec * 60])
}
const chrome = await puppeteer.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  userDataDir: path.resolve('work/browser-playback'),
  args: ['--disable-background-networking', '--no-default-browser-check', '--no-first-run', '--disable-sync'],
})
try {
  const p = await chrome.newPage()
  await p.goto(pathToFileURL(path.resolve('index.html')).href)
  await p.waitForFunction(() => document.querySelector('video')?.currentTime > 0.25, { timeout: 15000 })
  await p.evaluate(() => { document.querySelector('video').currentTime = 17.73 })
  await p.waitForFunction(() => {
    const t = document.querySelector('video').currentTime
    return t > 0.1 && t < 2
  }, { timeout: 10000 })
  const playback = await p.evaluate(() => {
    const v = document.querySelector('video')
    return {
      playing: !v.paused,
      duration: v.duration,
      width: v.videoWidth,
      height: v.videoHeight,
      loop: v.loop,
    }
  })
  const result = {
    count,
    black,
    duplicates,
    stills,
    playback,
    largestChanges: movement.sort((a, b) => b[1] - a[1]).slice(0, 8),
  }
  console.log(result)
  fs.writeFileSync('work/checks.json', JSON.stringify(result, null, 2))
} finally {
  await chrome.close()
}
