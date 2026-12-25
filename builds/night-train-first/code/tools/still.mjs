// node tools/still.mjs name '{"p":[..],"t":[..]}' ... Renders stills into out/.
import {open,root} from './lib.mjs'
const a=process.argv.slice(2),opt=a[0]?.startsWith('--')?a.shift().slice(2):'1280x720',[w,h]=opt.split('x').map(Number);const s=await open({w,h,q:process.env.Q||''})
try{for(let i=0;i<a.length;i+=2){const ms=await s.p.evaluate(o=>window.shot(o),JSON.parse(a[i+1]));await s.grab(`${root}/out/${a[i]}.png`);console.log(a[i],ms+'ms')}}finally{await s.close()}
