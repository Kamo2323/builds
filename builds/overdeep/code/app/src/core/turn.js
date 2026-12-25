// Waiting without a clock. A tab that nobody looks at gets no pictures from the browser, and its timers run once a second, after a few minutes once a minute.
// Every place that waited for one of them stood still there until somebody came back. Messages that a page sends to itself arrive at once in any tab.
const c = new MessageChannel(), line = [], post = f => { line.push(f); c.port2.postMessage(0); }, open = new Set(); c.port1.onmessage = () => line.shift()();
const turn = start => new Promise(q => { const f = () => { if (open.delete(f)) q(); }; open.add(f); document.hidden ? post(f) : start(f); });
document.addEventListener('visibilitychange', () => { if (document.hidden) for (const f of open) post(f); }); // the ones that were already waiting when the tab went behind
export const soon = () => turn(f => setTimeout(f, 0)); // the next free moment
export const frame = () => turn(f => requestAnimationFrame(f)); // the next picture, or the next free moment when there are none
