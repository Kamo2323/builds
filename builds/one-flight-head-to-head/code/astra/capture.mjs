// node capture.mjs NAME FRAMES [WIDTH] [SAMPLES] [SHUTTER]
// node capture.mjs test/still 0,240,480 1920 80 .44      single frames as PNG
// node capture.mjs test/clip 0-120 960 8 .44             a range of frames as MP4
import { chromium } from 'playwright-core'
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
const [name,frames='0,96,192,288,384,479',width='768',ns='1',sh='0.42']=process.argv.slice(2)
const FPS=Number(process.env.FPS||60); const w=Number(width), h=w*9/16, still=frames.includes(','), [start,last,step=1]=frames.split('-').map(Number)
const list=still?frames.split(',').map(Number):Array.from({length:Math.ceil((last-start)/step)},(_,i)=>start+i*step)
const final=name.startsWith('parts/')
const tick=Date.now()
fs.mkdirSync(path.dirname(name),{recursive:true})
const server=http.createServer((q,r)=>{
 const p=path.resolve('.'+decodeURIComponent(q.url.split('?')[0]))
 if(!p.startsWith(process.cwd()+'/')||!fs.existsSync(p)){r.writeHead(404);r.end();return}
 r.writeHead(200,{'content-type':{'.html':'text/html','.js':'text/javascript','.jpg':'image/jpeg','.png':'image/png'}[path.extname(p)]||'application/octet-stream'})
 fs.createReadStream(p).pipe(r)
})
server.listen(0,'127.0.0.1')
await once(server,'listening')
let b,ff,end,issue=false
const log=[]
try{
 b=await chromium.launch({channel:'chrome',headless:true,args:[...(process.env.GPU || '').split(' ').filter(Boolean), ...(process.platform==='darwin'?['--use-angle=metal']:[]),'--disable-dev-shm-usage','--enable-gpu','--ignore-gpu-blocklist','--disable-gpu-watchdog','--disable-background-timer-throttling','--disable-renderer-backgrounding','--no-first-run']})
 const page=await b.newPage({viewport:{width:640,height:360}})
 page.on('console',m=>{console.log(m.text().slice(0,5200));if(m.text().includes('GL_INVALID')||m.type()==='error'&&!m.text().includes('404'))issue=true})
 page.on('pageerror',e=>{console.error(e);issue=true})
 if(!still){
  ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','png','-r',String(FPS/step),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','3','-preset',final?'medium':'veryfast','-crf',final?'13':'16','-movflags','+faststart',name+'.tmp.mp4'],{stdio:['pipe','ignore','inherit']})
  end=once(ff,'close')
 }
 await page.goto('http://127.0.0.1:'+server.address().port+'/index.html?w='+w+'&h='+h+'&samples='+ns+'&shutter='+sh+'&fps='+FPS)
 await page.waitForFunction(()=>window.shoot||window.err,null,{timeout:240000})
 if(issue||await page.evaluate(()=>window.err))throw Error('startup')
 console.log('ready in',Date.now()-tick)
 for(const i of list){
  const before=Date.now()
  let result
  try{
   result=await page.evaluate(k=>window.shoot(k),i)
  }catch(e){
   if(!final||!log.length||!/context lost|GPU did not finish|Target page, context or browser has been closed|Page crashed/i.test(String(e)))throw e
   console.error('Saving the completed frames after GPU interruption at',i,String(e))
   break
  }
  const {png,tris,main,draws,pose}=result
  if(issue||png.length<300) throw Error('render '+i)
  const data=Buffer.from(png.split(',')[1],'base64')
  if(still) fs.writeFileSync(name+'-'+String(i).padStart(4,'0')+'.png',data)
  if(!still&&!ff.stdin.write(data))await once(ff.stdin,'drain')
  log.push({i,ms:Date.now()-before,tris,main,draws,pose})
  if(still||i%12===0)console.log(i,Date.now()-before,'ms',main,tris,pose,'total',(Date.now()-tick)/1000)
 }
 if(ff){ff.stdin.end();if((await end)[0])throw Error('ffmpeg failed');fs.renameSync(name+'.tmp.mp4',name+'.mp4')}
 fs.writeFileSync(name+'.json',JSON.stringify({start:tick,end:Date.now(),samples:+ns,shutter:+sh,log}))
 console.log('finished',name,log.length,'in',(Date.now()-tick)/1000)
}finally{
 if(ff&&!ff.stdin.writableEnded)ff.stdin.end()
 if(b)await b.close()
 server.close()
}
