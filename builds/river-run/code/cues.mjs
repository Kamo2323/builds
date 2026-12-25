import { writeFileSync } from 'node:fs'
import { strokes, hits, gates, distance, random } from './common.js'

const fps = 60,
  F = (t) => Math.max(0, Math.round(t * fps))
const z = (n) => String(n).padStart(2, '0')
const tc = (f) => '00:00:' + z(Math.floor(f / fps)) + ':' + z(f % fps)
const at = (g, offset = 0) => {
  let f = 0
  while (distance(f / fps) < g + offset) f++
  return f
}
const cues = []
const add = (frame, where, note) => cues.push([frame, where, note])
function birds(city) {
  const rng = random(city ? 42 : 168),
    frames = []
  for (let i = 0; i < (city ? 15 : 6); i++) {
    rng()
    rng()
    rng()
    frames.push(F((city ? 11.8 : 1.55) + rng() * 0.52))
  }
  return frames.sort((a, b) => a - b)
}
const tropical = birds(false),
  pigeons = birds(true)
const strokesTable = strokes.map(([start, sign, length], i) => {
  const f = (p) => F(start + p * length),
    side = sign === 1 ? 'Right' : 'Left'
  return [i + 1, side, f(0.12), f(0.19), f(0.42), f(0.55), f(0.72)]
})
const slaps = [
  'Open with white water already striking the bow.',
  'Carry the low slap into the first cluster of drops.',
  'A standing wave hits hard. Let the hull ring under the spray.',
  'The next crest breaks across the left rail.',
  'The hull lands in the last large trough.',
  'A smaller wave slaps the side as the rapids ease.',
  'Brush the water with the left rail during the flinch.',
  'Let a small splash trail into the first open stretch.',
  'The bow starts to chatter in the faster current.',
  'A low wave rolls under the hull.',
  'The crest breaks across the nose. Start to lose the hull resonance.',
  'A side gust throws spray over the falling canoe.',
  'A second burst catches the paddler mid roll.',
  'A sheet of foam covers the lens. Collapse the stereo width.',
  'Muffle the high end under the last rush of white water.',
]
hits.forEach(([a], i) => {
  add(F(a), 'Bow', slaps[i])
  if (a + 0.074 >= 0) add(F(a + 0.074), 'Lens', 'Add a close scatter of wet ticks.')
})
add(
  0,
  'Wide',
  'Start inside the rapids. Keep a low wooden rattle and short, uneven breaths close to the listener.',
)
add(27, 'Canopy', 'Bring the patter of rain through the river noise.')
add(90, 'Banks', 'Ease the roar over 36 frames. Bring up insects and rain on broad leaves.')
add(
  tropical[0],
  'Ahead',
  'Six small birds cross the channel. Scatter calls and soft wing beats on frames ' +
    tropical.join(', ') +
    '.',
)
add(133, 'Overhead', 'Pick out drops falling from the hanging roots.')
add(155, 'Right', 'Rustle wet leaves above the right rail.')
add(161, 'Right', 'Start a dry hiss as the snake leaves the branch.')
add(176, 'Right to center', 'Speed up the hiss and add a short rush of air.')
add(184, 'Close right', 'The open mouth fills the view. Clip the hiss at its loudest point.')
add(187, 'Head', 'Catch a sharp breath as the paddler recoils to the left.')
add(195, 'Behind right', 'Let the last leaf shake die behind the canoe.')
add(228, 'Ahead', 'Open the forest reverb as the mist clears.')
add(244, 'Wide', 'Bring in a thin spring breeze through the first gap in the foliage.')
add(262, 'Canopy', 'Introduce a soft rustle for the drifting petals. Keep individual petals quiet.')
add(at(gates[0]), 'Wide', 'Let the rain fall away. Keep a low continuous hiss along the hull.')
add(343, 'Right bank', 'Add one distant bird as the head begins to turn toward the volcano.')
add(415, 'Wide', 'Leave space for the view. Keep the bow ripple and a little wind.')
add(513, 'Ahead', 'Let the paddle tail reflect off the first stone arch.')
add(534, 'Overhead', 'Begin a short, hollow return as the paddler looks up.')
add(548, 'Ahead', 'First city light. Introduce distant voices, footsteps and crockery through the opening.')
add(at(gates[1], -1.56), 'Overhead', 'The camera crosses the near rim of the red bridge.')
add(at(gates[1]), 'Overhead', 'Center the short stone echo directly above the canoe.')
add(at(gates[1], 1.56), 'Behind', 'The red bridge clears. Spread the voices to both banks.')
add(615, 'Left', 'Bring in a slow wooden oar creak and the gondola bow wave.')
add(652, 'Left', 'Raise the rowlock and water sounds as the head turns toward the gondola.')
add(680, 'Close left', 'The black prow passes. Pan a soft double slap of wake down the left side.')
add(693, 'Left', 'Pass the seated couple. Keep voices indistinct.')
add(700, 'Right', 'Add the moored skiff knocking against wood.')
add(707, 'Left rear', 'The gondolier slips past. Let the oar trail off behind.')
add(
  pigeons[0],
  'Ahead',
  'Start the pigeon wing beats. The takeoffs fall on frames ' + pigeons.join(', ') + '.',
)
add(719, 'Right bank', 'The woman waves. Place one light call above the crowd.')
add(732, 'Overhead', 'Spread the fast flutter as the birds fan out.')
add(754, 'Behind', 'Let wing beats and the skiff recede.')
add(775, 'Ahead', 'Introduce the lowest band of the falls beneath the city sound.')
add(798, 'Stone', 'Bring back a deeper echo for the second arch.')
add(813, 'Overhead', 'Reflect the final right pull from the arch ceiling.')
add(821, 'Ahead', 'The sunset breaks through. Drop the crowd and bring the falls forward.')
add(at(gates[2], -1.56), 'Overhead', 'The camera crosses the near rim of the canal bridge.')
add(at(gates[2]), 'Overhead', 'Peak the bridge echo. Start the forward head snap.')
add(at(gates[2], 1.56), 'Behind', 'Clear the far side. Widen the wind and let the roar build.')
add(867, 'Ahead', 'Thin the near water noise as the horizon ends.')
add(909, 'Hull', 'Add a short wood strain as the bow begins to tip.')
add(at(gates[3], -2.43), 'Bow', 'The tip clears the lip. Pull the slap out of the center.')
add(
  at(gates[3]),
  'All around',
  'The camera passes the lip. Drop the low hull vibration and let the waterfall move behind.',
)
add(958, 'Wide', 'The valley and rainbow open below. Leave a breath of space inside the wind.')
add(979, 'Sides', 'Bring the falling sheets of water up on both sides.')
add(1009, 'Head', 'Start the roll. Sweep the wind with the paddle.')
add(1034, 'Close', 'Hit the white spray. Let the wind break into bubbles.')
add(1068, 'Cut', 'Cut all sound on the first black frame. Leave the final 12 frames silent.')
cues.sort((a, b) => a[0] - b[0])
const intro = `# River run sound cues

The 18 second master is silent. All events use the 60 fps master clock. Frame 0 is the first picture. Timecode uses hours, minutes, seconds and frames. At 48 kHz, multiply the frame number by 800 to get the sample offset. Left and right follow the paddler.

## Paddle strokes

Each number is a frame. Give each catch a short splash, deepen it on the pull and leave a thin trail of drops after the blade clears. The first stroke starts before picture. The last stroke ends before the fall.

| Stroke | Side | Catch | Pull | Exit splash | Blade clears | Drips end |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
`
const notes = `
## River and action

These are proposed sound placements. The lens cues mark the first wet ticks of each burst. Let the following drops scatter over the next few frames.

| Frame | Timecode | Position | Cue |
| ---: | --- | --- | --- |
`
writeFileSync(
  'out/cues.md',
  intro +
    strokesTable.map((row) => '| ' + row.join(' | ') + ' |').join('\n') +
    '\n' +
    notes +
    cues.map(([f, where, note]) => '| ' + [f, tc(f), where, note].join(' | ') + ' |').join('\n') +
    '\n',
)
