// node tools/at.mjs WxH samples name t [name t ...]   stills from the film path
import {writeFileSync} from 'node:fs';import {open,root} from './lib.mjs'
const [size,n,...r]=process.argv.slice(2),[w,h]=size.split('x').map(Number),s=await open({w,h})
try{for(let i=0;i<r.length;i+=2){const ms=await s.p.evaluate((t,n)=>filmFrame(t,n,Math.round(t*30)),+r[i+1],+n);writeFileSync(`${root}/out/${r[i]}.png`,await s.grab(null));console.log(r[i],r[i+1],ms+'ms')}}finally{await s.close()}
