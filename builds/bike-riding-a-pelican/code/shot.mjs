// node shot.mjs name cols t1 t2 ...   -> build/shots/name.jpg contact sheet (one time = full size)
import pp from 'puppeteer-core';import fs from 'fs';import {execFileSync} from 'child_process';
const [name,cols,...ts]=process.argv.slice(2);const d='build/shots/';fs.mkdirSync(d+name,{recursive:true});for(const f of fs.readdirSync(d+name))fs.unlinkSync(d+name+'/'+f);
const b=await pp.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'}),headless:true,args:['--hide-scrollbars','--allow-file-access-from-files']});
const p=await b.newPage();p.on('pageerror',e=>console.log('PAGEERROR',e.message||e));p.on('console',m=>console.log('console',m.text()));await p.setViewport({width:1920,height:1080});await p.evaluateOnNewDocument(()=>{window.__manual=true});
await p.goto('file:///'+process.cwd().replace(/\\/g,'/').replace(/^\//,'')+'/out/the-eye.svg#manual');
let i=0;for(const t of ts){const q=Date.now();await p.evaluate(t=>seek(t),+t);await p.screenshot({path:`${d}${name}/${String(i++).padStart(3,'0')}.jpg`,type:'jpeg',quality:95});process.stdout.write(t+':'+(Date.now()-q)+'ms ')}
await b.close();const c=+cols,rows=Math.ceil(ts.length/c);
execFileSync('ffmpeg',['-v','error','-y','-i',`${d}${name}/%03d.jpg`,'-vf',`scale=${c==1?1920:Math.floor(1980/c)}:-1:flags=lanczos,tile=${c}x${rows}:padding=4`,'-frames:v','1','-update','1',`${d}${name}.jpg`]);console.log('\n'+d+name+'.jpg');
