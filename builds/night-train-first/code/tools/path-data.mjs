// node tools/path-data.mjs > audio/path.json   camera position and heading 100 times a second, in track space
import {film,END} from '../src/film.js'
const o=[];for(let i=0;i<=END*100;i++){const f=film(i/100);o.push([...f.p,...f.t,f.ins,f.door[1],f.door[2]].map(v=>+v.toFixed(3)))}
console.log(JSON.stringify(o))
