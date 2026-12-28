import test from 'node:test'
import assert from 'node:assert/strict'
import { Slide } from './src/driving/slide.js'

const input = { hand:1, space:true, gas:1, stop:0, go:35, fast:35, nose:0,
  path:0, ground:1, vx:0, vz:35, fwd:0 }
const step = (slide, changes={}) => slide.step(1/120, {...input, ...changes})

test('Steering and the handbrake start a drift in either direction', () => {
  for (const hand of [-1, 1]) {
    const s = step(new Slide(), {hand})
    assert.equal(s.dir, hand)
    assert.ok(s.on > 0)
    assert.ok(Number.isFinite(s.push) && Number.isFinite(s.run))
  }
})
test('Steering alone and airborne inputs do not start a drift', () => {
  assert.equal(step(new Slide(), {space:false}).dir, 0)
  assert.equal(step(new Slide(), {ground:0}).dir, 0)
})
test('Releasing the controls on a straight ends the drift', () => {
  const s = step(new Slide())
  for(let i=0; i<480; i++) step(s, {gas:0, hand:0, space:false})
  assert.equal(s.dir, 0)
  assert.ok(s.on < 0.001)
})
