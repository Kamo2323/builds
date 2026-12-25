// node render.mjs [workers] [from] [to] [sub] [out]  -> MP4 with real motion blur (SUB sub-frames averaged per frame)
import pp from 'puppeteer-core';import fs from 'fs';import {spawn,execFileSync} from 'child_process';
const [W=5,A=0,B=18,SUB=4,OUT='out/the-eye.mp4']=process.argv.slice(2).map((x,i)=>i<4?+x:x);const FPS=60,SH=.62;
const n0=Math.round(A*FPS),n1=Math.round(B*FPS),per=Math.ceil((n1-n0)/W);const dir='build/seg';fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});let done=0;const T0=Date.now();
async function work(w){const a=n0+w*per,b=Math.min(n1,a+per);if(a>=b)return;
 const br=await pp.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'}),headless:true,protocolTimeout:600000,args:['--hide-scrollbars','--allow-file-access-from-files']});const p=await br.newPage();p.on('pageerror',e=>console.log('PAGEERROR',e.message||e));await p.setViewport({width:1920,height:1080});await p.evaluateOnNewDocument(()=>{window.__manual=true});await p.goto('file:///'+process.cwd().replace(/\\/g,'/').replace(/^\//,'')+'/out/the-eye.svg#manual');
 const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(FPS*SUB),'-c:v','mjpeg','-i','-','-vf',`format=gbrp,${SUB>1?`tmix=frames=${SUB}:weights=${Array(SUB).fill(1).join(' ')},select='eq(mod(n\\,${SUB})\\,${SUB-1})',`:''}setpts=N/${FPS}/TB`,'-r',String(FPS),'-c:v','libx264rgb','-preset','ultrafast','-crf','4',`${dir}/${w}.mkv`],{stdio:['pipe','inherit','inherit']});const end=new Promise((ok,no)=>ff.on('close',c=>c?no(new Error('ffmpeg '+c)):ok()));
 for(let n=a;n<b;n++){for(let s=0;s<SUB;s++){const t=(n+(SUB>1?(s/(SUB-1)-.5)*SH*(SUB-1)/SUB:0))/FPS;await p.evaluate(t=>seek(t),t);const buf=await p.screenshot({type:'jpeg',quality:97,optimizeForSpeed:true});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r))}if(++done%60==0)console.log(done+'/'+(n1-n0),((Date.now()-T0)/1000|0)+'s')}
 ff.stdin.end();await end;await br.close()}
await Promise.all(Array.from({length:W},(_,w)=>work(w)));
fs.writeFileSync(dir+'/list.txt',fs.readdirSync(dir).filter(f=>f.endsWith('.mkv')).sort((a,b)=>parseInt(a)-parseInt(b)).map(f=>`file '${f}'`).join('\n'));
const snd=A==0&&B==18&&fs.existsSync('build/sound.wav');
execFileSync('ffmpeg',['-v','error','-y','-f','concat','-i',dir+'/list.txt',...(snd?['-i','build/sound.wav']:[]),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','17','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',...(snd?['-c:a','aac','-b:a','256k']:[]),'-movflags','+faststart',OUT],{stdio:'inherit'});
console.log('done',OUT,(fs.statSync(OUT).size/1e6).toFixed(1)+'MB',((Date.now()-T0)/1000|0)+'s');
