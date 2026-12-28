// How the car drives (src/driving, docs/driving.md). Owner: the builder of the driving. create(g) gives the vehicle back that g.core.vehicles.add(...) made: g.vehicle, she starts in its seat.
import { boxCar } from '../../core/index.js'; import { hypercar, Road, lapJoints, view, back, keys } from '../../driving/part.js';
export default { name: 'driving', order: 80,
  create(g) {
    const { core, path, start, span, hud } = g, lap = g.real.world, road = path ? new Road(path, { span: lap ? [0, path.length] : span, closed: lap && path.closed !== false, joints: lap ? lapJoints(g.map?.loop, path.zero) : null }) : null;
    const v = hypercar(core, { at: [start.at[0], start.at[1] + .06, start.at[2]], yaw: start.yaw, road, hud }); road?.find(...start.at); v.view = view(core, v, { camera: g.ctx.camera }); v.road = road; v.back = () => back(core, v, road); core.on('tick', keys(core, v)); return v;
  },
  plain(g) { const { at, yaw } = g.start; return boxCar(g.core, { at: [at[0], at[1] + .06, at[2]], yaw }); },
};
