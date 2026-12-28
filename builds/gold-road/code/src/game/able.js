// Can this computer play it? Asked before anything big is loaded. Returns null (yes) or { title, text, go, again }: go true = it may be tried all the same after a click, again true = a click loads the page again.
const SOFT = /swiftshader|llvmpipe|basic render|softpipe|lavapipe/i;
export async function able(win = window) {
  const n = win.navigator, ua = n.userAgent || '', phone = /Mobi|Android|iPhone|iPad/i.test(ua) || n.maxTouchPoints > 0; let fell = 0; try { fell = +win.sessionStorage.getItem('gr-fell') || 0; } catch {}
  if (phone && !win.matchMedia('(any-pointer:fine)').matches) return { title: 'Gold Road needs a computer', text: 'It is played with keyboard and mouse. Open this address in Chrome on a laptop or a PC.' };
  if (win.isSecureContext === false) return { title: 'This address has to begin with https', text: 'The browser lets a page use the graphics card only over a safe connection.' };
  if (!n.gpu) return { title: 'This browser cannot show the game', text: /Mac OS X/.test(ua) && !/Chrome/.test(ua) ? 'Open it in Chrome. Safari can do it from version 26 on macOS 26.' : 'Open it in a current Chrome or Edge.' };
  let a = null; try { a = await n.gpu.requestAdapter({ powerPreference: 'high-performance' }); } catch {}
  if (!a) return fell ? { title: 'The graphics card is not coming back', text: 'It gave up more than once, so the browser has stopped using it. Close the browser completely, open it again and come back here.', again: true } : { title: 'The browser found no graphics card', text: 'In Chrome open Settings, then System, switch on "Use graphics acceleration when available" and restart Chrome. Then come back here.', again: true };
  const i = a.info || {}, name = [i.vendor, i.architecture, i.device, i.description].join(' '); if (!a.features.has('texture-compression-bc')) return { title: 'This graphics chip cannot read the pictures of the game', text: 'It needs a chip made for a PC or a Mac.' };
  if (i.isFallbackAdapter || a.isFallbackAdapter || SOFT.test(name)) return { title: 'The browser runs without your graphics card', text: 'The game will be very slow like this. In Chrome open Settings, then System, switch on "Use graphics acceleration when available" and restart Chrome. Or click to try it anyway.', go: true };
  return null;
}
