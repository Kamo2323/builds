import sharp from 'sharp'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
const run = (app, args) => execFileSync(app, args, { maxBuffer: 24 * 1024 * 1024 })
const movie = 'out/river.mp4'
const info = JSON.parse(
  run('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', movie]),
)
const [s] = info.streams
if (
  info.streams.length !== 1 ||
  s.width !== 1920 ||
  s.height !== 1080 ||
  s.codec_name !== 'h264' ||
  s.pix_fmt !== 'yuv420p' ||
  s.avg_frame_rate !== '60/1' ||
  +s.nb_frames !== 1080 ||
  +s.duration !== 18
)
  throw Error('Incorrect export')
run('ffmpeg', [
  '-v',
  'error',
  '-y',
  '-i',
  movie,
  '-vf',
  'select=not(mod(n\\,30))',
  '-fps_mode',
  'passthrough',
  '-start_number',
  '0',
  'work/half-%02d.png',
])
const w = 480,
  h = 270,
  gap = 12,
  caption = 36,
  edge = 28
const bg = '#101114',
  pad = (n) => String(n).padStart(2, '0')
const tiles = []
for (let i = 0; i < 36; i++) {
  const path = 'work/half-' + pad(i) + '.png'
  if ([2, 8, 14, 24, 32].includes(i)) writeFileSync('out/still-' + pad(i / 2) + '.png', readFileSync(path))
  const left = edge + (i % 6) * (w + gap),
    top = edge + Math.floor(i / 6) * (h + caption + gap)
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${caption}">
   <g font-family="Menlo,monospace" font-size="16"><text x="1" y="24" fill="#edede8">${pad(i >> 1)}.${i % 2 ? 5 : 0} s</text>
   <text x="${w - 2}" y="24" text-anchor="end" fill="#9ea5ae">F${String(30 * i).padStart(4, '0')}</text></g></svg>`
  tiles.push(
    { input: await sharp(path).resize(w, h).png().toBuffer(), left, top },
    { input: Buffer.from(svg), left, top: top + h },
  )
}
await sharp({
  create: {
    width: edge * 2 + 6 * w + 5 * gap,
    height: edge * 2 + 6 * (h + caption) + 5 * gap,
    channels: 3,
    background: bg,
  },
})
  .composite(tiles)
  .png()
  .toFile('out/contact-sheet.png')
const sha256 = createHash('sha256').update(readFileSync(movie)).digest('hex')
const verify = {
  sha256,
  codec: s.codec_name,
  pix_fmt: s.pix_fmt,
  width: s.width,
  height: s.height,
  fps: s.avg_frame_rate,
  count: s.nb_frames,
  seconds: s.duration,
  bytes: info.format.size,
}
writeFileSync('work/verified.json', JSON.stringify(verify, null, 2))
console.log(verify)
