// What is seen of the car: the Riptide (src/car, docs/car.md). create(g) returns { group, name, update(vehicle) }. group: +z ahead, y = 0 on the road, origin in the middle between the axles.
import { riptide } from '../../car/index.js'; import { webCar } from '../../car/web.js'; import { modelCar } from '../car.js'; import { carBody } from '../../pages/core-doll.js';
export default { name: 'car', order: 90,
  async create(g) { const c = g.q.has('oldcar') ? await modelCar() : g.ctx.film || ['carsource', 'carbake', 'nocabin', 'livemirror'].some(k => g.q.has(k)) ? await riptide(g.ctx) : await webCar(g.ctx); /* playing: one small file, one mesh per surface (docs/car.md). &carsource: built from the big files as in the film */ if (c.seat && g.vehicle.seat) g.vehicle.seat = c.seat; g.scene.add(c.group); c.update(g.vehicle); return c; },      // the box car's seat is 13 cm too high for this roof
  plain(g) { const c = carBody(); c.name = 'plain blue car'; g.scene.add(c.group); c.update(g.vehicle); return c; },
  update(dt, g) { g.part.car.update(g.vehicle, dt); },
};
