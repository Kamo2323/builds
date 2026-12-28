// The light rules of wgsl.js as nodes for materials.
import { wgslFn, wgsl } from 'three/tsl'; import * as W from './wgsl.js';
const base = wgsl(W.CONST), at = wgslFn(W.gridAt), side = wgslFn(W.gridSide), sky = wgslFn(W.skyAt);
export const sunShade = wgslFn(W.sunShade, [base]), leafTint = wgslFn(W.leafTint, [base]), pointLight = wgslFn(W.pointLight, [at, side]), pointMean = wgslFn(W.pointMean, [at, side]), skyAt = sky, crownAlong = wgslFn(W.crownAlong, [base]), skyDrift = wgslFn(W.skyDrift, [sky]);
