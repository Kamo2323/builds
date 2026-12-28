// ?page=game   the game. This file is small: it shows the start picture, says what is wrong before anything big is loaded, makes files arrive over a bad line (src/game/net.js) and starts src/game/main.js, a bundle of its own.
// A start that fails says so, one click tries again. Nobody ever gets an old copy unasked: only on the builders' own server, when somebody's file does not build right now, the last copy that passed the check runs instead (public/game/kept-2.js) and says so.
// &kept forces that copy, &live forbids it. docs/game.md
import { sheet } from '../game/hud.js'; import { screen } from '../menu/screen.js'; import { install } from '../game/net.js'; import { able } from '../game/able.js';
const G = (window.G ||= {}), q = new URLSearchParams(location.search), hold = q.has('hold'), N = (G.net = install()), hud = sheet(), log = e => console.warn('game: ' + String(e?.stack || e).slice(0, 1500)), again = () => location.reload();
if (hold) document.getElementById('gr-menu')?.remove(); else { const S = hud.screen = screen(); S.watch = () => ({ got: N.got, open: N.open, wants: N.wants, trouble: N.trouble }); }
// The page died without saying goodbye (tab killed, out of memory): the next start in this tab is lighter (src/shared/level.js reads gr-fell)
try { const s = sessionStorage; if (s.getItem('gr-run')) { s.setItem('gr-fell', (+s.getItem('gr-fell') || 0) + 1); if (s.getItem('gr-here')) s.setItem('gr-place', s.getItem('gr-here')); } s.removeItem('gr-here'); s.setItem('gr-run', '1'); addEventListener('pagehide', () => s.removeItem('gr-run')); addEventListener('pageshow', e => { if (e.persisted) s.setItem('gr-run', '1'); }); } catch {}
const live = '/build/..%2Fgame/main.js', kept = '/game/kept-2.js', stop = (a, b, f) => { G.failed ||= a + '. ' + b; hud.stop(a, b, f); };                    // two bundles of their own, so a broken file elsewhere cannot stop this one
// A script that did not arrive is asked for again under another name: browsers remember the failure of the first
const load = async url => { for (let i = 0; ; i++) try { const u = N.stamped(url); return await import(i ? u + (u.includes('?') ? '&' : '?') + 'again=' + i : u); } catch (e) { if (i > 5 || !(e instanceof TypeError) || !/fetch|import|load/i.test(e.message)) throw e; if (i > 1) hud.screen?.say('Loading', 'The connection is gone, trying again'); await new Promise(k => setTimeout(k, Math.min(8000, 400 * 2 ** i))); } };
const run = async url => (await load(url)).play(hud), sorry = e => { log(e); const net = e instanceof TypeError && /fetch|import/i.test(e.message); stop(net ? 'The connection was lost' : 'The game could not start', (net ? '' : String(e?.message || e).replace(/^Error: /, '').slice(0, 200) + '. ') + 'Click to try again.', again); if (!net) G.failed = String(e?.stack || e); };
const no = await able().catch(e => (log(e), null));
if (no && !no.go) stop(no.title, no.text, no.again ? again : null);
else {
  if (no && hud.screen && !navigator.webdriver) await hud.screen.ask(no.title, no.text);
  try { await run(q.has('kept') ? kept : live); }
  catch (e) { if (/BUILD /.test(String(e)) && /^(127\.0\.0\.1|localhost)$/.test(location.hostname) && !q.has('live') && !q.has('kept')) { log(e); G.kept = String(e.message).slice(0, 400); try { await run(kept); } catch (e2) { log(e2); sorry(e); } } else sorry(e); }
}
