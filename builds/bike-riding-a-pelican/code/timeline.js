// Shared clock for every part. Plain browser script (also eval'd by node). Seconds.
var TL = {
  DUR: 18, FPS: 60, SUB: 4,
  blink: [1.10, 1.26, 1.32, 1.62],      // start closing, shut, start opening, open
  spin: [1.6, 4.6],                     // iris wheel accelerates
  saccade: 2.7,                         // eye darts
  dilate: [3.6, 4.8],                   // pupil opens
  dive: [4.5, 6.5],                     // camera goes through the pupil, chain ring passes the lens ~5.9
  ride: 6.5,                            // ride is full frame from here
  snap: 8.2,                            // reins snap, bell rings, headlight comes on, pelican surges
  white: [9.35, 9.9, 10.5],             // cloud swallows the lens, fully white, burst out into night
  push: [12.6, 16.3],                   // camera pushes into the pelican's eye (36x)
  macro: [14.6, 16.3],                  // macro eye resolves over it
  wake: [15.8, 16.9],                   // reflection fades back up in the pupil
  end: 18                               // identical to 0
};
var M = {
  clamp: function(x,a,b){a=a==null?0:a;b=b==null?1:b;return Math.max(a,Math.min(b,x))},
  lerp: function(a,b,t){return a+(b-a)*t},
  inv: function(a,b,x){return M.clamp((x-a)/(b-a))},
  ss: function(a,b,x){var t=M.inv(a,b,x);return t*t*(3-2*t)},
  sss: function(a,b,x){var t=M.inv(a,b,x);return t*t*t*(t*(t*6-15)+10)},
  pulse: function(t,c,up,dn){return t<c-up||t>c+dn?0:t<c?M.ss(c-up,c,t):1-M.ss(c,c+dn,t)}
};
