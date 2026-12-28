// How much game time a picture gets. const tick = beat(); then once per picture: dt = tick(t), t in milliseconds from requestAnimationFrame.
// A 60 Hz screen gives 16.4 or 17.1 ms where 1/60 s is meant: those little errors are left out, but only while they do not pile up, so the game runs at the right speed on every screen (24 to 1,000 Hz, tools/check/beat.mjs).
// Below 20 pictures a second it is slow motion on purpose: a step is never longer than .05 s. After a long stop nothing is made up for.
export function beat(STEP = 1 / 60, most = .05, even = () => false) {
  let last = 0, owe = 0; return t => {
    const real = last ? Math.max(0, (t - last) / 1000) : STEP; last = t; if (real > .1) { owe = 0; return most; }
    if (even()) {
      const goal = Math.max(1, Math.min(3, Math.round(real / STEP))) * STEP, e = owe + real - goal;
      const dt = Math.abs(real - goal) < .003 && Math.abs(e) < .004 ? goal + e * .1 : Math.max(.001, real + owe);
      owe += real - dt; if (dt > most + .0005) { owe = 0; return most; } return Math.min(dt, most);
    }
    const dt = Math.abs(real - STEP) < .003 && Math.abs(owe + real - STEP) < .004 ? STEP : Math.max(.001, real + owe); owe += real - dt; if (dt > most) { owe = 0; return most; } return dt;
  };
}
