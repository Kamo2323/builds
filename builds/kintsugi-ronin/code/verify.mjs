import { launch } from './browser.mjs'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
const browser = await launch()
try {
  const page = await browser.newPage()
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text())
  })
  await page.setViewport({ width: 1280, height: 800 })
  let url = 'file://' + process.cwd() + '/index.html'
  await page.goto(url)
  await page.click('#play')
  await page.select('#speed', '.5')
  await page.evaluate(() => {
    let b = document.querySelector('#seek')
    b.value = 302
    b.dispatchEvent(new Event('input'))
  })
  await page.waitForFunction(() => document.querySelector('#clock').value === '05:02')
  const hash = async () =>
    createHash('sha256')
      .update(await page.evaluate(() => document.querySelector('canvas').toDataURL()))
      .digest('hex')
  await page.screenshot({ path: 'tests/live-film.png' })
  await page.click('#explore')
  await page.mouse.move(716, 418)
  await page.mouse.down()
  await page.mouse.move(405, 375, { steps: 10 })
  await page.mouse.up()
  await page.mouse.wheel({ deltaY: -133 })
  await page.mouse.down({ button: 'right' })
  await page.mouse.move(432, 345, { steps: 4 })
  await page.mouse.up({ button: 'right' })
  for (let id of ['wire', 'gold', 'clay', 'beauty']) {
    await page.click('#' + id)
    assert.equal(await page.$eval('#' + id, (b) => b.getAttribute('aria-pressed')), 'true')
  }
  await page.click('#reset')
  await page.evaluate(() => {
    const slider = document.querySelector('#amount')
    slider.value = 52
    slider.dispatchEvent(new Event('input'))
  })
  await page.waitForFunction(() => document.querySelector('#amountText').textContent === '52%')
  await new Promise((resolve) => setTimeout(resolve, 270))
  assert.equal(await page.$eval('#amount', (el) => el.value), '52')
  await page.click('#reset')
  await page.waitForFunction(() => document.querySelector('#amountText').textContent === '0%')
  console.log('Manual fracture and reset passed.')
  await page.click('#shatter')
  await page.waitForFunction(() => document.querySelector('#shatter').disabled)
  await new Promise((resolve) => setTimeout(resolve, 842))
  await page.screenshot({ path: 'tests/live-shatter.png' })
  await page.waitForFunction(() => !document.querySelector('#shatter').disabled)
  await page.click('#film')
  await page.click('#play')
  await page.waitForFunction(() => document.querySelector('#seek').value > 305)
  console.log('Playback, speed, scrub, modes, orbit, pan, zoom, reset and shatter passed.')
  await page.goto(url + '?capture')
  const grab = async (t) => page.evaluate((t) => window.capture(768, 432, t, 3), t)
  for (let t of [0, 2.42, 5.08, 8.53, 11.31]) {
    let a = await grab(t)
    await grab(3.22)
    let b = await grab(t)
    console.log(t, 'stable', a === b)
    assert(a === b, 'different frames at ' + t)
  }
  assert.deepEqual(errors, [])
  console.log('No script or shader errors.')
} finally {
  await browser.close()
}
