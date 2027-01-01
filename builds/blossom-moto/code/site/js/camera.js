// THE CAMERA. One single take, no cuts. A small drone that follows him: it hangs on the same way he rides (so it never flies through a pillar), and a list of places
// along the road says how far behind, how high, how far to the side it wants to be and where in the picture he should stand. Everything goes through springs that are solved exactly,
// so the picture is the same for any step of time. On top: it is left behind when he pulls away, looks into the curves, leans a little, shakes a little with speed and landings.
import * as T from 'three'
import * as K from './track.js'
import {Chase} from './chase.js'
const {clamp,mix,sm} = K, TAU = Math.PI*2, RAD = Math.PI/180
const z = (id,f=0) => { const q = K.zone(id); return q.a+(q.b-q.a)*f }
// ---- the shot list. [place, {
//   d: metres behind him along the way, h: metres over the way, l: metres to the right of him, x y: where his chest stands in the picture (-1..1, 0 0 = middle, + = right, up),
//   hz: where the horizon lies in the picture (-1..1), wz: 0 = the height of the camera comes from h, 1 = it comes from hz (then h does nothing): in the flights this keeps sun, volcano and sky in the picture however steep he falls,
//   up: 0 = the horizon stays level, 1 = the camera stands on the road like he does (loop), fov: vertical opening in degrees, roll: share of his lean the camera takes over, tilt: camera leans by itself (rad, + = right) }]
// a value that a line does not name runs smoothly from the line before to the next line that names it
const F0 = K.zone('flip').a
export const SHOTS = [
  [K.S0,              {d:4.42, h:1.58, l:.47,  x:-.10, y:-.075, up:0,   fov:47, roll:.10, hz:.16, wz:0}],                       // 01: the way the sun, the volcano and he stand is measured in the storyboard
  [K.S0+1.6,          {d:4.30, h:1.55, l:.50, x:-.10, y:-.075, fov:47}],
  [K.S0+6.5,          {d:4.10, h:1.30, l:1.20, x:.02,  y:-.06, fov:49, hz:.12, wz:1}],                              // a step to the side: one sees the front wheel come up. From here on the horizon stays in the picture
  [z('dive',.35),     {d:4.30, h:1.36, l:.45,  x:.00,  y:-.16, fov:53, hz:.28}],                                    // 02
  [z('dive',.80),     {d:4.30, h:1.25, l:.35,  x:.00,  y:-.26, fov:56, hz:.34}],
  [z('bowl',.4),      {d:3.95, h:1.05, l:.30,  x:0,    y:-.24, up:0,   fov:63, hz:.26}],
  [z('ridgeA',.3),    {d:4.40, h:1.95, l:.85,  x:-.02, y:-.26, fov:56, roll:.16, hz:.26}],                          // 03
  [z('ridgeB',.5),    {d:4.40, h:1.80, l:-.60, x:.00,  y:-.26, fov:57, roll:.18, hz:.26}],
  [z('ridgeC',.5),    {d:4.30, h:1.65, l:.50,  x:0,    y:-.20, fov:55, roll:.14, hz:.24}],
  [z('kick1',.35),    {d:4.30, h:1.25, l:.70,  x:-.02, y:-.12, fov:52, roll:.08, hz:.14}],
  [z('jump1',.10),    {d:4.70, h:1.90, l:1.10, x:-.04, y:-.02, fov:50, hz:.20}],                                    // 04
  [z('jump1',.45),    {d:4.10, h:1.35, l:1.30, x:-.06, y:-.08, fov:51, hz:.34}],
  [z('jump1',.80),    {d:4.20, h:.62,  l:.90,  x:-.03, y:-.20, fov:54, hz:.38}],
  [z('jump1',.97),    {h:1.05, y:-.27, fov:55, hz:.44}],
  [z('pillarA',.6),   {d:3.85, h:.90,  l:.55,  x:-.02, y:-.24, fov:63, roll:.12, hz:.30}],
  [z('pillarB',.6),   {d:3.95, h:1.05, l:-.45, x:.08,  y:-.20, fov:62, roll:.12, hz:.18, wz:1}],
  [z('kick2',.3),     {d:4.30, h:1.35, l:-.05,  x:.05,  y:-.08, up:0,   fov:57, roll:.06, hz:.02, wz:1}],
  [z('jump2',.10),    {d:3.30, h:2.35, l:.36, x:.02,  y:-.18, up:0,   fov:57, hz:.18, wz:1}],                 // 05: he hangs alone in the air, bike across, sun far left, volcano left of him, the fall whole on the right
  [z('jump2',.45),    {d:3.25, h:2.30, l:.36, x:.03,  y:-.18, fov:57, hz:.24}],
  [z('jump2',.78),    {d:4.30, h:1.30, l:0,    x:0,    y:-.33, fov:57, hz:.42}],
  [z('jump2',.97),    {h:.95,  y:-.44, fov:57, hz:.58, wz:1}],
  [z('roof1a',.40),   {d:5.20, h:1.60, l:1.20,  x:-.08,  y:-.30, fov:57, roll:.1, hz:.50, wz:1}],                       // 06: high enough to look over the roof into the sea of clouds
  [z('roof1b',.6),    {d:4.40, h:1.45, l:2.00,  x:-.26,  y:-.26, fov:57, hz:.50}],
  [z('roof1c',.80),   {d:4.60, h:1.70, l:1.70, x:-.18, y:-.14, fov:55, hz:.40}],
  [z('jump3',.17),    {d:5.10, h:1.70, l:1.60, x:-.04, y:.04,  fov:54, hz:.34}],                                    // 07: the camera hangs back so that one sees the ridge break
  [z('jump3',.55),    {d:3.90, h:.75,  l:1.30, x:-.06, y:-.04, fov:55, hz:.40}],
  [z('jump3',.92),    {d:4.20, h:1.10, l:.90,  x:-.04, y:-.20, hz:.46}],
  [z('roof2a',.7),    {d:4.40, h:1.75, l:1.50,  x:-.12, y:-.24, fov:57, hz:.40, wz:1}],
  [z('roof2b',.7),    {d:4.40, h:1.30, l:1.10,  x:-.12, y:-.14, fov:58, hz:.16, wz:1}],
  [z('jump4',.3),     {d:4.60, h:1.70, l:.7,  x:-.08, y:-.30, fov:60, hz:.10, wz:1}],                          // 08: the ring has to fit in above him, so the lens is wide and looks level
  [z('jump4',.80),    {d:4.30, h:1.45, l:.95, x:-.10, y:-.38, fov:66, hz:.10}],
  [z('sky1',.30),     {d:3.25, h:1.15, l:1.05, x:-.06, y:-.40, up:0, fov:72, roll:.12, hz:.08, wz:1}],
  [z('sky1',.66),     {d:3.02, h:1.85, l:1.15, x:-.03, y:-.52, up:0, fov:90, roll:.12, hz:-.26, wz:1}],
  [z('sky2',.6),      {d:4.30, h:1.80, l:.2,  x:-.06, y:-.36, up:0,  fov:76, tilt:0, hz:.05, wz:1}],
  [z('loop',.08),     {d:4.40, h:1.80, l:0,  x:0,    y:-.34, up:0,   fov:74, roll:0, wz:0}], [z('loop',.97),     {d:4.80, h:1.80, l:-.4,  x:0,    y:-.24, up:0,  fov:58, tilt:0}],
  [z('sky3',.45),     {d:4.80, h:1.80, l:.60,  x:0,    y:-.26, up:0,  fov:60, roll:.18, hz:.12, wz:1}],
  [z('sky4',.6),      {d:4.60, h:1.75, l:-.60, x:0,    y:-.28, fov:61, hz:.10}],
  [z('branchA',.55),  {d:4.50, h:1.85, l:-1.7, x:-.08, y:-.27, fov:62, roll:.10, hz:.16}],                          // 09: trunk left, sun ahead, volcano right, the branch sweeps to the right
  [z('branchB',.15),  {d:4.50, h:1.50, l:.3,   x:.03,  y:-.24, fov:61, roll:.16, hz:.20, wz:0}],
]
const LP = K.zone('loop')
// THE ORBIT. Where the camera has to stand in the world and not behind the road: a = direction in which it looks at him (degrees, 0 = north, + = right), e = upwards (+) or down on him (-), D = metres between lens and chest,
// x y fov as above, ro = the camera leans by itself (degrees, + = right). Used for the end (branch and flip)
const lps = f => LP.a+(LP.b-LP.a)*f
export const ORB = [[ // the ring: at his side, horizon nearly level
  [lps(-.30), {a:10,  e:-9,  D:4.1, x:-.06, y:-.28, fov:66, ro:0}],
  [lps(-.12), {a:17,  e:-7,  D:3.9, x:-.06, y:-.24, fov:59, ro:0}],
  [lps(.00),  {a:14,  e:-1,  D:4.1, x:-.10, y:-.20, fov:57, ro:1}],
  [lps(.11),  {a:4,   e:5,   D:4.1, x:-.08, y:-.18, fov:56, ro:3}],
  [lps(.22),  {a:-8,  e:6,   D:4.0, x:-.08, y:-.10, fov:55, ro:4}],
  [lps(.34),  {a:-12, e:6,   D:3.9, x:-.04, y:-.02, fov:55, ro:4}],
  [lps(.45),  {a:-9,  e:4,   D:3.9, x:.02, y:.06,  fov:55, ro:2}],
  [lps(.545), {a:-9,  e:1,   D:4.1, x:.03, y:.06,  fov:55, ro:0}],
  [lps(.64),  {a:-23, e:-2,  D:4.6, x:-.12, y:.03,  fov:55, ro:-3}],
  [lps(.75),  {a:-38, e:-7,  D:5.2, x:-.22, y:.00,  fov:55, ro:-5}],
  [lps(.87),  {a:-41, e:-11, D:5.2, x:-.25, y:-.08, fov:55, ro:-4}],
  [lps(1.0),  {a:-36, e:-9,  D:5.0, x:-.20, y:-.17, fov:54, ro:-2}],
    [lps(1.15), {a:-33, e:-16, D:4.6, x:-.04,  y:-.29, fov:52, ro:0}], [lps(1.20), {a:-34, e:-13.5, D:4.5, x:-.01, y:-.31, fov:52, ro:0}],
  [lps(1.30), {a:-37, e:-5, D:4.4, x:-.02,  y:-.31, fov:51, ro:0}],                                            // low behind him: now the tree towers over him
  [lps(1.45), {a:-42, e:1,   D:4.3, x:-.16, y:-.24, fov:51, ro:0}],
  [z('branchA',.05), {a:-39, e:1,   D:4.5, x:-.10, y:-.27, fov:52, ro:0}],
  [z('branchA',.45), {a:-29, e:-4,  D:4.5, x:-.03, y:-.25, fov:52, ro:0}],
  [z('branchA',.7),  {a:-26, e:-1,  D:3.9, x:-.04, y:-.19, fov:55, ro:0}],
  [z('branchB',.0),  {a:-27, e:0,   D:3.8, x:-.04, y:-.18, fov:55, ro:1}]],
[
  [z('branchA',.3),   {a:-22, e:-6,  D:4.6, x:-.03, y:-.25, fov:54, ro:0}],
  [z('branchA',.7),   {a:-26, e:-1,  D:3.9, x:-.04, y:-.19, fov:55, ro:0}],
  [z('branchB',.00),  {a:-27, e:0,  D:3.8, x:-.04, y:-.18, fov:55, ro:1}],
  [z('branchB',.25),  {a:-13, e:-2,  D:4.3, x:-.02, y:-.19, fov:50, ro:2}],
  [z('branchB',.50),  {a:0,   e:0,   D:5.7, x:-.11, y:-.16, fov:45, ro:1}],                                      // out to the right of the limb: now one sees it from the side, its underside and its broken end
  [z('branchB',.75),  {a:12,  e:3,   D:6.2, x:-.22, y:-.10, fov:43, ro:0}],
  [z('branchB',1.),   {a:19.5,  e:4,   D:6.4, x:-.27, y:-.05, fov:42, ro:0}],
  [F0-1,              {a:21.5,  e:5,    D:6.5, x:-.26, y:-.01, fov:42, ro:0}],
  [F0+6,              {a:21,  e:8,    D:6.9, x:-.16, y:.00, fov:42, ro:0}],                                        // 10: free in the air, trunk left, volcano right of him
  [F0+12,             {a:18,  e:6,   D:6.4, x:-.10, y:-.02, fov:42, ro:0}],
  [F0+17,             {a:13,  e:0,   D:6.0, x:-.08, y:-.03, fov:42, ro:0}],
  [F0+22,             {a:5,   e:-5,  D:5.7, x:-.12, y:-.02, fov:42, ro:0}],
  [F0+27,             {a:-5,  e:-4,  D:5.5, x:-.20, y:.03, fov:42, ro:0}],
  [F0+32,             {a:-12, e:-1.6, D:5.3, x:-.26, y:.07, fov:42, ro:0}],
  [F0+36,             {a:-13, e:-.6, D:5.1, x:-.27, y:.08, fov:42, ro:0}],
  [F0+40,             {a:-13, e:-.5, D:5.0, x:-.27, y:.08, fov:42, ro:0}],
],
[ // the ridge: the camera keeps its direction while he swings through the bends, so one sees him from his sunny left side, the edge of the road and the clouds far below, then he turns in before it again
  [z('bowl',-.30),    {a:9,   e:-8,  D:4.8, x:.00, y:-.24, fov:54, ro:0}],
  [z('bowl',.35),     {a:9,  e:-9,  D:4.5, x:.02, y:-.20, fov:51, ro:-1}],
  [z('ridgeA',.0),    {a:5,  e:-9,  D:4.4, x:.05, y:-.18, fov:49, ro:-2}],
  [z('ridgeA',.5),    {a:0,   e:-9,  D:4.3, x:.05, y:-.17, fov:48, ro:-3}],
  [z('ridgeB',.0),    {a:12,  e:-9,  D:4.5, x:.08, y:-.17, fov:48, ro:-1}],
  [z('ridgeB',.5),    {a:16,  e:-8,  D:4.5, x:.04, y:-.18, fov:48, ro:3}],
  [z('ridgeB',1),     {a:11,  e:-6,  D:4.4, x:.00, y:-.18, fov:48, ro:3}],
  [z('ridgeC',.6),    {a:5,   e:-3,  D:4.3, x:-.02, y:-.16, fov:49, ro:0}],
  [z('kick1',.1),     {a:3,   e:1,   D:4.2, x:-.02, y:-.12, fov:51, ro:0}],
  [z('kick1',.8),     {a:0,   e:9,   D:4.0, x:-.04, y:-.08, fov:53, ro:0}],
  [z('jump1',.08),    {a:-6,  e:5,   D:4.5, x:-.05, y:-.02, fov:52, ro:0}],
  [z('jump1',.3),     {a:-10, e:-2,  D:4.6, x:-.05, y:-.04, fov:51, ro:0}]],
[ // pillar and waterfall: low and close on the pillar with the fall towering over him; then he leaves, the camera falls behind and sinks, he rises above the line of the hills and drops through the picture
  [z('jump1',.8),     {a:0,  e:-13.5, D:4.6, x:.00,  y:-.26, fov:53, ro:0}],
  [z('pillarA',.0),   {a:5,  e:-15, D:4.6, x:-.01, y:-.26, fov:54, ro:0}],
  [z('pillarA',.6),   {a:7.5,   e:-12, D:4.5, x:-.04, y:-.27, fov:51, ro:0}],
  [z('pillarB',.2),   {a:11,   e:-7.5,  D:4.5, x:-.07, y:-.27, fov:49, ro:-1}],
  [z('pillarB',.7),   {a:14.5,  e:-3,  D:4.5, x:-.10, y:-.25, fov:48, ro:-1}],
  [z('kick2',.3),     {a:17,  e:1,   D:4.5, x:-.14, y:-.19, fov:49, ro:0}],
  [z('jump2',.05),    {a:18,  e:2,   D:4.5, x:-.12, y:-.06, fov:51, ro:0}],
  [z('jump2',.22),    {a:16,  e:0,   D:4.2, x:-.14, y:.02, fov:52, ro:0}],
  [z('jump2',.42),    {a:12,  e:-2,  D:4.1, x:-.19, y:.02, fov:52, ro:0}],
  [z('jump2',.62),    {a:7,   e:-7,  D:4.2, x:-.23, y:-.10, fov:52, ro:0}],
  [z('jump2',.82),    {a:8,   e:-17, D:4.5, x:-.20, y:-.29, fov:53, ro:0}],
  [z('jump2',.97),    {a:13,  e:-28, D:5.0, x:-.12, y:-.45, fov:57, ro:0}],
  [z('roof1a',.25),   {a:12,  e:-30, D:5.0, x:-.10, y:-.47, fov:57, ro:0}],
  [z('roof1a',.6),    {a:12,  e:-24, D:5.0, x:-.08, y:-.39, fov:54, ro:0}]],
[ // the first roof from its dip over the ridge, the jump from roof to roof from below left (the temple wall rises over him), far away in its middle; the second roof from the right, he before the sun
  [z('roof1a',.25),   {a:12,  e:-30, D:5.0, x:-.10, y:-.47, fov:57, ro:0}],
  [z('roof1a',.6),    {a:12,  e:-24, D:5.0, x:-.08, y:-.39, fov:54, ro:0}],
  [z('roof1a',1),     {a:13,  e:-14, D:4.9, x:-.08, y:-.24, fov:50, ro:0}],
  [z('roof1b',.7),    {a:18,  e:-3,  D:4.8, x:-.05, y:-.20, fov:47, ro:0}],
  [z('roof1c',.5),    {a:24,  e:6,   D:4.7, x:.00,  y:-.16, fov:46, ro:0}],
  [z('roof1c',1),     {a:22,  e:11,  D:4.9, x:.04,  y:-.10, fov:46, ro:0}],
  [z('jump3',.25),    {a:21,  e:8,   D:6.0, x:.12,  y:-.02, fov:47, ro:0}],
  [z('jump3',.5),     {a:17,  e:4.5,   D:7.6, x:.03,  y:.04, fov:48, ro:0}],
  [z('jump3',.75),    {a:4,   e:-8,  D:6.8, x:.00,  y:-.05, fov:48, ro:0}],
  [z('roof2a',.0),    {a:-10, e:-18, D:5.5, x:-.04,  y:-.26, fov:49, ro:0}],                     // over the front ridge of the roof, not through it
  [z('roof2a',.5),    {a:-20, e:-12, D:5.0, x:-.10, y:-.25, fov:48, ro:0}],
  [z('roof2b',.0),    {a:-27, e:-5,  D:4.9, x:-.16, y:-.20, fov:47, ro:0}],
  [z('roof2b',.5),    {a:-27, e:1,   D:4.9, x:-.16, y:-.20, fov:48, ro:0}],
  [z('roof2b',1),     {a:-17, e:4,   D:4.9, x:-.12, y:-.18, fov:50, ro:0}],
  [z('jump4',.35),    {a:-6,  e:1,   D:4.9, x:-.08, y:-.25, fov:55, ro:0}],
  [z('jump4',.7),     {a:1,   e:-5,  D:4.8, x:-.08, y:-.34, fov:60, ro:0}],
  [z('jump4',1),      {a:3,   e:-10, D:4.5, x:-.08, y:-.40, fov:67, ro:0}]]]
const OW = [s => sm(lps(-.30), lps(-.08), s)*(s < z('branchB',.3) ? 1 : 0), s => sm(z('branchA',.35), z('branchB',.10), s), s => sm(z('bowl',-.3), z('bowl',.5), s)*(1-sm(z('jump1',.06), z('jump1',.28), s)),
  s => sm(z('jump1',.60), z('pillarA',.3), s)*(s < z('roof1b',.3) ? 1 : 0), s => sm(z('roof1a',.45), z('roof1b',.2), s)*(1-sm(z('jump4',.20), z('jump4',.95), s))]
// every value as its own smooth curve over s (monotone cubic: no overshoot between two lines)
const CH = ['d','h','l','x','y','up','fov','roll','tilt','hz','wz'], CUR = {}
for (const c of CH) {
  const P = SHOTS.filter(q => q[1][c] !== undefined).map(q => [q[0], q[1][c]]), n = P.length, D = [], M = []
  for (let i = 0;i < n-1;i++) D.push((P[i+1][1]-P[i][1])/(P[i+1][0]-P[i][0])); for (let i = 0;i < n;i++) M.push(i === 0 || i === n-1 || D[i-1]*D[i] <= 0 ? 0 : 3*(P[i+1][0]-P[i-1][0])/((2*(P[i+1][0]-P[i][0])+P[i][0]-P[i-1][0])/D[i-1]+(P[i+1][0]-P[i][0]+2*(P[i][0]-P[i-1][0]))/D[i]))
  CUR[c] = s => { if (s <= P[0][0]) return P[0][1]; if (s >= P[n-1][0]) return P[n-1][1]; let i = 0; while (P[i+1][0] < s) i++; const h = P[i+1][0]-P[i][0], t = (s-P[i][0])/h, a = t*t, b = a*t; return (2*b-3*a+1)*P[i][1]+(b-2*a+t)*h*M[i]+(3*a-2*b)*P[i+1][1]+(b-a)*h*M[i+1] }
}
// smooth curves through all lines of ORB (natural speeds)
const ORC = ORB.map(R => { const o = {}; for (const c of ['a','e','D','x','y','fov','ro']) { const X = R.map(q => q[0]), Y = R.map(q => q[1][c]), n = X.length, h = i => X[i+1]-X[i], d = i => (Y[i+1]-Y[i])/h(i), m = X.map((_,i) => i === 0 ? d(0) : i === n-1 ? d(n-2) : (d(i-1)*h(i)+d(i)*h(i-1))/(h(i)+h(i-1))); o[c] = s => { const p = clamp(s, X[0], X[n-1]); let i = 0; while (i < n-2 && X[i+1] < p) i++; const H = h(i), t = (p-X[i])/H, a = t*t, b = a*t; return (2*b-3*a+1)*Y[i]+(b-2*a+t)*H*m[i]+(3*a-2*b)*Y[i+1]+(b-a)*H*m[i+1] } } return o })
export const shot = s => { const o = {}; for (const c of CH) o[c] = CUR[c](s); return o }
// ---- vectors as arrays
const add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], nrm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0]/l, a[1]/l, a[2]/l] }, crs = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
// the way, softened over a few metres (a drone does not follow every bend of a ramp)
const W = [-1, -.72, -.45, -.2, 0, .2, .45, .72, 1], WG = W.map(x => Math.exp(-3*x*x)), WS = WG.reduce((a,b) => a+b)
function way(s,w) { const p = [0, 0, 0], n = [0, 0, 0], r = [0, 0, 0], f = [0, 0, 0], q = {}; for (let i = 0;i < 9;i++) { let x = s+W[i]*w, g = WG[i]/WS, back = 0; if (x < 0) { back = x; x = 0 } K.at(x, 0, 0, q); p[0] += (q.x+q.f[0]*back)*g; p[1] += (q.y+q.f[1]*back)*g; p[2] += (q.z+q.f[2]*back)*g; for (let k = 0;k < 3;k++) { n[k] += q.n[k]*g; r[k] += q.r[k]*g; f[k] += q.f[k]*g } } return {p, n:nrm(n), r:nrm(r), f:nrm(f)} }
// spring without overshoot, exact for any step: [value, speed] towards g with quickness w (1/s)
const spr = (S,k,g,w,dt) => { const v = k+'_', x = S[k]-g, e = Math.exp(-w*dt), c = S[v]+w*x; S[k] = g+(x+c*dt)*e; S[v] = (S[v]-w*c*dt)*e }
const put = (S,k,g) => { S[k] = g; S[k+'_'] = 0 }
// slow wandering of a hand, sum of sines: a pure function of time
// smooth noise -1..1 along the road
const hsh = (i,k) => { const x = Math.sin(i*127.1+k*311.7)*43758.5453; return (x-Math.floor(x))*2-1 }, rough = (x,k) => { const i = Math.floor(x), f = x-i, u = f*f*f*(f*(f*6-15)+10); return hsh(i, k)*(1-u)+hsh(i+1, k)*u }
const wob = (t,a,b,c) => Math.sin(t*a+b)*.55+Math.sin(t*a*2.17+c)*.3+Math.sin(t*a*4.6+b*3.1)*.15
export class Cam {
  constructor(cam) { this.c = cam; this.S = null; this.w = 0; this.w_ = 0; this.mine = new Chase(way, turnAt, upright); this.force = typeof location !== 'undefined' && new URLSearchParams(location.search).has('chase') }
  save() { return this.S && {...this.S} }
  cut() { this.S = null }
  update(dt,r,G) {
    if (r.cut) { this.S = null; r.cut = false; this.mine.S = null }
    if (!this.S && r.cam0) { this.S = {...r.cam0}; r.cam0 = null }
    const g = shot(r.s), first = !this.S, S = this.S ||= {}, air = r.air ? 1 : 0
    // how his body stands beside and above the planned way
    const o = K.at(r.s), [qx,qy,qz,qw] = r.q, HB = 1, e = [r.x+2*(qx*qy-qw*qz)*HB-o.x-o.n[0]*HB, r.y+(1-2*(qx*qx+qz*qz))*HB-o.y-o.n[1]*HB, r.z+2*(qy*qz+qw*qx)*HB-o.z-o.n[2]*HB], t = dot(e, o.r), u = air ? dot(e, o.n) : -1.15*(1-Math.cos(r.lean)),   // in a bend he lies lower
       bend = K.zoneAt(r.s).kind === 'gap' || r.mode !== 'play' ? 0 : turnAt(r.s+4+r.v*.42)
    const goal = {...g, t:clamp(t, -9, 9), u:clamp(u, -9, 9), tb:clamp(t, -9, 9), ub:clamp(u, -9, 9), lag:clamp(r.aF, -7, 12)*.09, gas:air ? 0 : r.throttle*sm(3, 12, r.v), fly:air, in:clamp(-bend*6, -.2, .2), lean:air ? 0 : r.lean, v:r.v}, quick = {d:7, h:7, l:6, x:5, y:5, up:9, hz:5, wz:6, fov:5, roll:5, tilt:4, t:5, u:7, tb:13, ub:16, lag:3.2, gas:3, fly:air ? 5 : 16, in:3.6, lean:4.5, v:4}
    for (const k in goal) if (first) put(S, k, k === 'lag' ? 0 : goal[k]); else spr(S, k, goal[k], quick[k], dt)
    // the first second: the lens glides up to him from the first picture on, so nothing stands still before the wheel bites
    const go = (1-Math.exp(-r.t/.5))*(1-sm(K.S0+1.5, K.S0+13, r.s))
    // the unevenness under his tyres goes into the lens: quick and small, tied to the place on the road, gone in the air, back with the contact
    const kd = K.zoneAt(r.s).kind, gr = Math.min(1.1, S.v/28)*(1-S.fly)*(kd === 'roof' ? 1.15 : 1), q1 = rough(r.s*.30, 1)+.5*rough(r.s*.66, 2), q2 = rough(r.s*.26, 3)+.4*rough(r.s*.57, 4), q3 = rough(r.s*.22, 5)
    const v = Math.min(1.1, S.v/28), d = Math.max(.2, S.d+S.lag-.62*go), a = way(r.s-d, 2.6), b = way(r.s, 1.6), W0 = [0, 1, 0]
    const N = nrm(add([W0[0]*(1-S.up), W0[1]*(1-S.up), W0[2]*(1-S.up)], a.n, S.up)), side = S.up > .5 ? a.r : nrm([a.r[0], a.r[1]*S.up*2, a.r[2]])
    // landing: the drone drops with him and swings back
    const tl = r.landT, hit = air || tl > 2.5 ? 0 : Math.min(1.5, r.landV/3)*Math.exp(-5.2*tl)*Math.sin(TAU*1.8*tl)*sm(0, .05, tl), tm = r.t, slow = .5+.5*v
    let P = add(add(a.p, side, S.l+S.t*.72-.16*go), N, S.h+S.u-hit*.30-.22*go)
    P = add(add(P, side, wob(tm, 1.7, .3, 1.9)*.035*slow), W0, wob(tm, 2.1, 2.2, .7)*.028*slow+q1*.004*gr)
    const NB = r.s > LP.a && r.s < LP.b ? b.n : nrm(add([0, 1-S.up, 0], b.n, S.up)), B = add(add(b.p, b.r, S.tb), NB, 1.12+S.ub-hit*.10)
    let fov = upright(S.fov+2.2*(v-.5)*sm(0, 1, v), this.c ? this.c.aspect : 16/9), tV = Math.tan(fov*RAD/2)
    if (S.wz > .001) { const dx = B[0]-P[0], dz = B[2]-P[2], el = Math.atan(S.y*tV)-Math.atan(S.hz*tV); P[1] += (B[1]-Math.hypot(dx, dz)*Math.tan(el)-P[1])*S.wz }
    let vx = S.x+S.in, vy = S.y, vr = S.tilt+S.lean*S.roll, fo = fov
    for (let i = 0;i < ORB.length;i++) { const w = OW[i](r.s); if (w > 0) { const O = ORC[i], az = O.a(r.s)*RAD, el = O.e(r.s)*RAD, D_ = O.D(r.s)+S.lag*.8, c = Math.cos(el); vx = mix(vx, O.x(r.s), w); vy = mix(vy, O.y(r.s), w); vr = mix(vr, O.ro(r.s)*RAD, w); fo = mix(fo, upright(O.fov(r.s), this.c ? this.c.aspect : 16/9), w); P = [mix(P[0], B[0]-Math.sin(az)*c*D_, w), mix(P[1], B[1]-Math.sin(el)*D_-hit*.30, w), mix(P[2], B[2]+Math.cos(az)*c*D_, w)] } }
    { const f2 = fo+3*clamp(S.lag, -.5, 1)+2*S.gas*(1-.5*sm(20, 30, S.v))-1.2*S.fly; fov = f2;                                                  // he pulls away: the lens opens and the camera falls back
       tV = Math.tan(f2*RAD/2) }
    P[1] += .5*sm(232, 246, r.s)*(1-sm(250, 278, r.s))   // over the mossy edge of the pillar
    // turn the camera until his chest stands where it should
    const tH = tV*(this.c ? this.c.aspect : 16/9), D = nrm(add(B, P, -1)), UU = nrm(add([0, 1-S.up, 0], way(r.s-d*.5, 3).n, S.up)); let X = nrm(crs(D, UU)), Y = crs(X, D)
    const sx = vx+wob(tm, 1.3, 1.1, 4.2)*.010*slow+q2*.0018*gr, sy = vy+wob(tm, 1.55, 3.3, .4)*.012*slow+hit*.05+q1*.0038*gr, F = nrm(add(add(D, X, -sx*tH), Y, -sy*tV)); X = nrm(crs(F, UU)); Y = crs(X, F)
    const ro = vr+wob(tm, .9, 5.1, 2.7)*.010*slow+hit*.012+q3*.0018*gr, Up = add([Y[0]*Math.cos(ro), Y[1]*Math.cos(ro), Y[2]*Math.cos(ro)], X, Math.sin(ro))
    this.v = {P, F, Up, X, Y, fov, tV, tH, d}
    let E = this.v
    // somebody plays: the camera behind him (chase.js) takes over with his first key, within a second, and stays until the next ride
    const ride = G?.ride, on = this.force || ride && !ride.auto && ride.S.started ? 1 : 0; if (!on) { this.w = this.w_ = 0; this.mine.S = null } else { if (this.force) this.w = 1; else spr(this, 'w', 1, 3.2, dt); const m = this.mine.view(dt, r, this.c ? this.c.aspect : 16/9), k = this.w > .999 ? 1 : this.w, l = (a,b) => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)]; E = {P:l(P, m.P), F:nrm(l(F, m.F)), Up:nrm(l(Up, m.Up)), fov:mix(fov, m.fov, k), play:1}; this.v = {...this.v, ...E} }
    if (this.c) { const c = this.c, {P,F,Up} = E; c.position.set(...P); c.up.set(...Up); c.lookAt(P[0]+F[0], P[1]+F[1], P[2]+F[2]); c.fov = E.fov }
  }
}
// a phone held upright: the lens opens, so that he and the ring do not run out of the narrow picture. Nothing happens from 1.4 : 1 on
const upright = (fov,asp) => asp >= 1.4 ? fov : Math.max(fov, 2/RAD*Math.atan(Math.min(1.06, Math.tan(fov*RAD/2)*Math.pow(1.4/asp, .5))))
// how the road bends to the right a few metres ahead, softened
let TB = null
function turnAt(s) {
  if (!TB) { const n = K.N>>2, h = K.arrays.h; TB = new Float64Array(n); for (let i = 0;i < n;i++) { let q = 0; for (let j = -4;j <= 4;j++) { const a = clamp(4*i+j*4-6, 0, K.N-1), b = clamp(4*i+j*4+6, 0, K.N-1); q += (h[b]-h[a])/3/9 } TB[i] = K.ZONES[K.arrays.q[clamp(4*i, 0, K.N-1)]].kind === 'gap' ? 0 : q } }
  const x = clamp(s, 0, TB.length-1.01), i = x|0; return TB[i]+(TB[i+1]-TB[i])*(x-i)
}
