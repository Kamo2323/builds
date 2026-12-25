// node tools/ev.mjs WxH samples name t 'js to run first' ...   film stills with a change applied beforehand
import {writeFileSync} from 'node:fs';import {open,root} from './lib.mjs'
const [size,n,...r]=process.argv.slice(2),[w,h]=size.split('x').map(Number),s=await open({w,h,q:process.env.Q||''})
try{for(let i=0;i<r.length;i+=3){const ms=await s.p.evaluate((t,n,c)=>{new Function(c)();return filmFrame(t,n,Math.round(t*30))},+r[i+1],+n,r[i+2]);writeFileSync(`${root}/out/${r[i]}.png`,await s.grab(null));console.log(r[i],ms+'ms')}}finally{await s.close()}
