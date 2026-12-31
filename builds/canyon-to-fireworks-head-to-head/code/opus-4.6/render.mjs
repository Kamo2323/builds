// node render.mjs [first frame] [last frame + 1]   1920x1080, 60 fps, into out/seg-<first>-<last>.mp4
import puppeteer from 'puppeteer';
import { writeFileSync, readFileSync, mkdirSync } from 'fs';
import http from 'http';
import path from 'path';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));

const W=1920, H=1080, FPS=60, TOTAL=1200;
const STILLS=[0,240,480,720,960,1199];
const MIME={'.html':'text/html','.js':'application/javascript','.mjs':'application/javascript','.json':'application/json'};

function serve(root,port){
  const s=http.createServer((req,res)=>{
    const fp=path.join(root,req.url==='/'?'index.html':req.url);
    try{const d=readFileSync(fp);res.writeHead(200,{'Content-Type':MIME[path.extname(fp)]||'application/octet-stream'});res.end(d);}
    catch{res.writeHead(404);res.end('Not found');}
  });
  return new Promise(r=>s.listen(port,'127.0.0.1',()=>r(s)));
}

async function main(){
  const startFrame=parseInt(process.argv[2]||'0');
  const endFrame=parseInt(process.argv[3]||String(TOTAL));
  const segPath=path.join(__dirname,'out',`seg-${startFrame}-${endFrame}.mp4`);

  mkdirSync(path.join(__dirname,'out'),{recursive:true});
  const PORT=8380;
  const server=await serve(__dirname,PORT);
  const browser=await puppeteer.launch({headless:'shell',
    args:['--no-sandbox','--disable-setuid-sandbox','--enable-webgl',...(process.platform==='darwin'?['--use-angle=metal']:[]),'--ignore-gpu-blocklist',`--window-size=${W},${H}`],
    defaultViewport:{width:W,height:H}});
  const page=await browser.newPage();
  page.on('pageerror',e=>console.error('ERR:',e.message));
  await page.evaluateOnNewDocument(()=>{window.__HEADLESS__=true;});
  await page.goto(`http://127.0.0.1:${PORT}/`,{waitUntil:'networkidle0',timeout:60000});
  await page.waitForFunction('window.__READY__===true',{timeout:30000});
  console.log(`Rendering frames ${startFrame}-${endFrame}`);

  // Warm up camera smoothing: render 60 frames before segment start (no output)
  const warmupStart = Math.max(0, startFrame - 60);
  console.log(`  Camera warmup: rendering frames ${warmupStart}-${startFrame} silently`);
  for (let f = warmupStart; f < startFrame; f++) {
    await page.evaluate((fn) => { window.film.renderFrame(fn); }, f);
  }
  console.log('  Warmup done');

  const ffmpeg=spawn('ffmpeg',['-y','-f','rawvideo','-pixel_format','rgba',
    '-video_size',`${W}x${H}`,'-framerate',String(FPS),'-i','pipe:0',
    '-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p',
    '-movflags','+faststart',segPath],{stdio:['pipe','inherit','inherit']});

  const t0=Date.now();
  for(let f=startFrame;f<endFrame;f++){
    const raw=await page.evaluate((fn,w,h)=>{
      window.film.renderFrame(fn);
      const c=window.film.renderer.domElement;
      const gl=c.getContext('webgl2')||c.getContext('webgl');
      const px=new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,px);
      const rs=w*4,fl=new Uint8Array(px.length);
      for(let r=0;r<h;r++){const s=r*rs,d=(h-1-r)*rs;fl.set(px.subarray(s,s+rs),d);}
      return Array.from(fl);
    },f,W,H);
    ffmpeg.stdin.write(Buffer.from(raw));

    if(STILLS.includes(f)){
      await page.evaluate(`window.film.renderFrame(${f})`);
      const png=await page.evaluate(()=>window.film.renderer.domElement.toDataURL('image/png'));
      writeFileSync(path.join(__dirname,'out',`still2-${String(f).padStart(4,'0')}.png`),Buffer.from(png.split(',')[1],'base64'));
      console.log(`  Still: ${f}`);
    }
    if(f%30===0){
      const el=(Date.now()-t0)/1000;
      const dn=(f-startFrame)/(endFrame-startFrame);
      console.log(`  ${f}/${endFrame} (${(dn*100).toFixed(0)}%) ${Math.round(el)}s`);
    }
  }
  ffmpeg.stdin.end();
  await new Promise(r=>ffmpeg.on('close',r));
  console.log(`Segment done: ${segPath} in ${Math.round((Date.now()-t0)/1000)}s`);
  await browser.close();
  server.close();
}
main().catch(e=>{console.error(e);process.exit(1);});
