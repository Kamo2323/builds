import { launch } from './browser.mjs'
import { writeFileSync } from 'node:fs'
const b = await launch()
try {
  let p = await b.newPage()
  p.on('pageerror', console.error)
  p.on('console', (m) => {
    if (!m.text().includes('ReadPixels')) console.log(m.text().slice(0, 1800))
  })
  await p.goto('file://' + process.cwd() + '/index.html?capture')
  let w = +(process.env.W || 1024)
  for (let t of process.argv.slice(2)) {
    let start = Date.now()
    let res = await p.evaluate(
      (w, t, cam, m) => window.draw(w, (w * 9) / 16, t, cam, m),
      w,
      +t,
      process.env.CAM ? JSON.parse(process.env.CAM) : null,
      +process.env.MODE || 0,
    )
    writeFileSync('tests/' + (process.env.P || 'f') + t + '.jpg', Buffer.from(res, 'base64'))
    console.log(t, Date.now() - start)
  }
} finally {
  await b.close()
}
