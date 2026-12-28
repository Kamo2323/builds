// Numbers every part shares. Same values in Blender through blender/world.py. Change them here only after changing research/HANDOVER.md.
// towards the sun, y up, right handed. ?sun=<degrees round, atan2(z, x)>,<height> tries another one (today 105,38: behind the driver's right shoulder on the opening road, so wall, car tail and towers get sun. Until 24 December 08:50 30,40, before 05:55 -30,40)
const at = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('sun')?.split(',').map(d => d * Math.PI / 180);
export const SUN_DIR = at ? [Math.cos(at[0]) * Math.cos(at[1]), Math.sin(at[1]), Math.sin(at[0]) * Math.cos(at[1])] : [-0.204, 0.6157, 0.7612];
export const SUN = 10, SKY = 2;                   // 1 unit = 10,000 lux
export const STEP = 1 / 60;
