import * as W from '../src/world.js';
const f = (x) => x.toFixed(2);
for (let t = 0; t <= 20; t += 1) {
  const s = W.planeState(t), c = W.cameraAt(t);
  const pr = W.profAt(s.pos[2]);
  const hw = W.halfWidthAt(s.pos[2], s.pos[1]);
  const u = s.pos[0] - pr.xc, cu = c.pos[0] - W.profAt(c.pos[2]).xc;
  const hwc = W.halfWidthAt(c.pos[2], c.pos[1]);
  console.log(`t=${t} plane z=${f(s.pos[2])} y=${f(s.pos[1])} u=${f(u)} hw=${f(hw)} floor=${f(pr.floor)} v=${f(s.speed)} yaw=${f(s.yaw*57.3)} pit=${f(s.pitch*57.3)} roll=${f(s.roll*57.3)} | cam z=${f(c.pos[2])} y=${f(c.pos[1])} u=${f(cu)} hw=${f(hwc)} fov=${f(c.fov)} focus=${f(c.focus)}`);
}
