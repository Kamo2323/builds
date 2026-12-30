// node render-film.mjs   All 1,200 frames into out/astra.mp4. Run it again to carry on where it stopped.
import fs from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const run=(program,args,opts={})=>{
 const result=spawnSync(program,args,{stdio:'inherit',...opts})
 if(result.error||result.status!==0)throw result.error||Error(program+' failed '+result.status)
 return result.stdout
}
const count=p=>Number(run('ffprobe',['-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',p],{stdio:['ignore','pipe','inherit']}))
const FRAMES=1200,PART=100,list=[]
fs.mkdirSync('parts',{recursive:true});fs.mkdirSync('out',{recursive:true})
for(let frame=0;frame<FRAMES;){
 const name='take-'+String(frame).padStart(4,'0'),path='parts/'+name
 if(!fs.existsSync(path+'.json')||!fs.existsSync(path+'.mp4'))run('node',['capture.mjs',path,frame+'-'+Math.min(frame+PART,FRAMES),'1920','80','.44'])
 const {log}=JSON.parse(fs.readFileSync(path+'.json'))
 if(!log.length||log.length!==count(path+'.mp4')||log.some(({i},k)=>i!==frame+k))throw Error(path+' is not complete, delete it and run again')
 list.push('file '+name+'.mp4\nduration '+(log.length/60).toFixed(9)+'\n');frame+=log.length
}
fs.writeFileSync('parts/list.txt',list.join(''))
run('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i','parts/list.txt','-c','copy','-movflags','+faststart','out/astra.mp4'])
if(count('out/astra.mp4')!==FRAMES)throw Error('wrong number of frames')
console.log('Done: out/astra.mp4')
