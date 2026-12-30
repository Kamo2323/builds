import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X} from './path.js'
import {spring} from './orchard.js'
import {water} from './water.js'
import {geology,ranges} from './stone.js'
import {coast} from './coast.js'
import {valley} from './valley.js'
import {town} from './town.js'
import {fireworks} from './embers.js'
import {activity} from "./details.js"
import {relief} from './arch-face.js'
import {summitWall} from './summit.js'
import {viaduct} from './viaduct.js'
import {regatta} from './regatta.js'
import {scans} from "./scans.js"
import {loadForest,plant,forestView} from './forest.js'
let step
export async function build(){await loadForest();spring();geology();await ranges();summitWall();coast();valley();viaduct();town();await scans();await relief();regatta();water();weather();activity();plant();step=fireworks()}
export function animate(t,st){step(t);forestView(-st.p.z)}
import {weather} from './weather.js'
