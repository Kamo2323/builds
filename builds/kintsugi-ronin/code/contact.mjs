import { launch } from './browser.mjs'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
mkdirSync('tests/thumbs', { recursive: true })
execFileSync('ffmpeg', [
  '-loglevel',
  'error',
  '-y',
  '-i',
  'out/ronin.mp4',
  '-vf',
  'select=not(mod(n\\,30)),scale=480:270:flags=lanczos',
  '-fps_mode',
  'passthrough',
  '-start_number',
  '0',
  'tests/thumbs/%02d.png',
])
const b = await launch()
try {
  let p = await b.newPage()
  const urls = Array.from(
    { length: 39 },
    (_, i) => pathToFileURL(resolve('tests/thumbs/' + String(i).padStart(2, '0') + '.png')).href,
  )
  await p.goto(pathToFileURL(resolve('tests/thumbs/00.png')).href)
  let jpg = await p.evaluate(async (urls) => {
    let c = document.createElement('canvas'),
      m = c.getContext('2d')
    c.width = 2520
    c.height = 2616
    let font = async (name, url) => {
      let f = new FontFace(name, 'url(../../fonts/' + url + '.woff2)')
      document.fonts.add(await f.load())
    }
    await Promise.all([font('Title', 'title'), font('Sans', 'ui')])
    m.fillStyle = '#101115'
    m.fillRect(0, 0, c.width, c.height)
    let print = (str, x, y, f, color = '#f4f1eb') => {
      m.font = f
      m.fillStyle = color
      m.fillText(str, x, y)
    }
    let accent = '#efc888',
      silver = '#a7a8ae'
    print('Kintsugi Ronin', 38, 128, '48px Title')
    print('19.5 seconds at 60 fps', 40, 185, '500 24px Sans', accent)
    print('One frame every half second', 40, 224, '22px Sans', silver)
    for (let i = 0; i < urls.length; i++) {
      let row = Math.floor((i + 1) / 5),
        col = (i + 1) % 5,
        x = 24 + col * 498,
        y = 24 + row * 322
      let img = new Image()
      img.src = urls[i]
      await img.decode()
      m.drawImage(img, x, y)
      print((i / 2).toFixed(1) + ' s', x, y + 301, '600 21px Sans', accent)
      print('Frame ' + String(i * 30).padStart(4, '0'), x + 92, y + 301, '20px Sans', silver)
      if (i === 0 || i === 23) print(i === 0 ? 'Film' : 'Explore', x + 396, y + 301, '600 21px Sans')
    }
    return c.toDataURL('image/jpeg', 0.966).split(',')[1]
  }, urls)
  writeFileSync('out/contact-sheet.jpg', Buffer.from(jpg, 'base64'))
} finally {
  await b.close()
}
