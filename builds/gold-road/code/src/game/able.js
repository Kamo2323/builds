// Can this computer play it? Asked before anything big is loaded. Returns null (yes) or { title, text, go, again }: go true = it may be tried all the same after a click, again true = a click loads the page again.
import { card } from '../shared/card.js';
const SOFT = /swiftshader|llvmpipe|basic render|softpipe|lavapipe/i;
// What to look at when the browser has WebGPU but gives no card, or only a slow stand-in. The switch for acceleration may well be on: an old driver or a card the browser has blocked looks the same from here. Facts: developer.chrome.com/docs/web-platform/webgpu/troubleshooting-tips and the implementation status in the wiki of gpuweb (read 29 December 2026)
const SWITCH = '"Use graphics acceleration when available" is on under Settings, System', SEE = 'The WebGPU line at chrome://gpu shows if the browser has blocked it.';
export const help = ua => !/Chrome\//.test(ua) ? 'Try it in a current Chrome or Edge.'
  : /Windows/.test(ua) ? `Install the newest driver for your graphics card and check that ${SWITCH}. Then close the browser completely and open it again. ${SEE}`
  : /Linux|X11/.test(ua) && !/CrOS|Android/.test(ua) ? 'On Linux, Chrome has it on only for some graphics cards. Update Chrome and the graphics driver first. If that does not help, switch on chrome://flags/#enable-unsafe-webgpu and chrome://flags/#enable-vulkan and restart Chrome. The WebGPU line at chrome://gpu shows if it worked.'
  : `Update the browser and check that ${SWITCH}. Then close it completely and open it again. ${SEE}`;
export async function able(win = window) {
  const n = win.navigator, ua = n.userAgent || '', phone = /Mobi|Android|iPhone|iPad/i.test(ua) || n.maxTouchPoints > 0; let fell = 0; try { fell = +win.sessionStorage.getItem('gr-fell') || 0; } catch {}
  if (phone && !win.matchMedia('(any-pointer:fine)').matches) return { title: 'Gold Road needs a computer', text: 'It is played with keyboard and mouse. Open this address in Chrome on a laptop or a PC.' };
  if (win.isSecureContext === false) return { title: 'This address has to begin with https', text: 'The browser lets a page use the graphics card only over a safe connection.' };
  if (!n.gpu) return { title: 'This browser cannot show the game', text: /Mac OS X/.test(ua) && !/Chrome/.test(ua) ? 'Open it in Chrome. Safari can do it from version 26 on macOS 26.' : 'Open it in a current Chrome or Edge.' };
  const a = (await card(n.gpu))?.adapter;
  if (!a) return fell ? { title: 'The graphics card is not coming back', text: 'It gave up more than once, so the browser has stopped using it. Close the browser completely, open it again and come back here.', again: true } : { title: 'The browser cannot use your graphics card for this', text: 'The game needs WebGPU. ' + help(ua), again: true };
  const i = a.info || {}, name = [i.vendor, i.architecture, i.device, i.description].join(' '); if (!a.features.has('texture-compression-bc')) return { title: 'This graphics chip cannot read the pictures of the game', text: 'It needs a chip made for a PC or a Mac.' };
  if (i.isFallbackAdapter || a.isFallbackAdapter || SOFT.test(name)) return { title: 'The browser runs without your graphics card', text: 'The game will be very slow like this. Click to try it anyway, or: ' + help(ua), go: true };
  return null;
}
