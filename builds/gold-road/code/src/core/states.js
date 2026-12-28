// The one table of what she can be doing (research/HANDOVER.md 6). bones: which part moves her skeleton. to: which states may follow.
export const STATES = {
  foot:  { bones: '13', text: 'on foot: stand, walk, jog, sprint, jump, slide, squeeze', to: ['wade', 'swim', 'climb', 'enter', 'fight', 'scene', 'down', 'aim'] },
  wade:  { bones: '13', text: 'on foot in water from 0.25 to 1.2 m', to: ['foot', 'swim', 'climb', 'enter', 'fight', 'scene', 'down', 'aim'] },
  swim:  { bones: '13', text: 'water above 1.2 m', to: ['wade', 'foot', 'climb', 'scene', 'down'] },
  climb: { bones: '13', text: 'hurdle, vault, mantle, climb, ladder', to: ['foot', 'wade', 'swim', 'down'] },
  enter: { bones: '13', text: 'walks to the door and gets in', to: ['drive', 'foot', 'wade', 'down'] },
  drive: { bones: '13', text: 'seated, hands follow the wheel', to: ['exit', 'scene'] },
  exit:  { bones: '13', text: 'gets out', to: ['foot', 'wade', 'swim', 'down'] },
  fight: { bones: '14b', text: 'fighting, moves freely', to: ['foot', 'wade', 'swim', 'scene', 'down', 'aim', 'climb'] },
  scene: { bones: '14b', text: 'two-person scene, the body is led', to: ['fight', 'foot', 'wade', 'swim', 'down', 'drive'] },
  down:  { bones: '14b', text: 'knocked down', to: ['foot', 'wade', 'swim', 'fight', 'scene'] },
  aim:   { bones: '14c arms and spine, 13 legs', text: 'pistol raised', to: ['foot', 'wade', 'swim', 'fight', 'scene', 'down', 'climb'] },
};
// How the body blends into a new state. half: half gone after that many seconds. time: finished after that many seconds. 0: a hard cut.
export function blendFor(from, to) {
  if (to === 'down') return { half: 0, time: 0 };
  if (to === 'scene') return { half: .05, time: .15 };
  if (to === 'aim') return { half: .07, time: .22 };
  if (from === 'aim') return { half: .1, time: .30 };
  return { half: .1, time: .4 };
}
