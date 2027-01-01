// WHICH LOOK. The played game has look b and the orange gear. ?look=a natural light only, ?look=old the picture of the first film (tag film-final).
// Recordings and test pictures (?man) say what they want: nothing = the old picture, which stays exactly as it was. Everybody asks here.
const Q = new URLSearchParams(typeof location === 'undefined' ? '' : location.search), play = typeof location !== 'undefined' && typeof document !== 'undefined' && !Q.has('man'), q = Q.get('look') ?? (play ? 'b' : '')
export const NAT = q === 'a' || q === 'b', REAL = q === 'b'
// riding gear of look b: 0 worn white, 1 to 3 see gear.js
export const GEAR = REAL ? +(Q.get('gear') ?? (play ? 3 : 0)) : 0
