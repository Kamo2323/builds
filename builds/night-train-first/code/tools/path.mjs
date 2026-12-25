// node tools/path.mjs WxH samples from to step   numbered stills along the film, for contact sheets
import {writeFileSync} from 'node:fs';import {open,root} from './lib.mjs'
const [size,n,a,b,d]=process.argv.slice(2),[w,h]=size.split('x').map(Number),s=await open({w,h});let i=0
try{for(let t=+a;t<=+b+1e-6;t+=+d){const ms=await s.p.evaluate((t,n)=>filmFrame(t,n,Math.round(t*30)),t,+n);writeFileSync(`${root}/out/path/${String(i++).padStart(3,'0')}.png`,await s.grab(null));if(i%8===1)console.log(t.toFixed(2),ms+'ms')}}finally{await s.close()}
