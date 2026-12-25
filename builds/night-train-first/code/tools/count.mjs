import {createServer} from 'node:http'
import * as d from '../src/dining.js'
const show=(n,k)=>{const o={};for(const[m,l]of k.parts)o[m]=Math.round(l.reduce((a,g)=>a+g.index.count/3,0));console.log(n,k.tris(),JSON.stringify(o))}
d.tableKits().forEach((k,i)=>show('table'+i,k));show('chair',d.chairKit());show('wall',d.wallKit());show('ceil',d.ceilingKit());show('floor',d.floorKit());show('end',d.endKit())
