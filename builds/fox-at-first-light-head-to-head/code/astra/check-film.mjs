import {execFileSync} from 'node:child_process'
import {strict as assert} from 'node:assert'
const file=process.argv[2]||'out/film.mp4'
const frames=[0,143,144,168,192,245,383,419,444,445,628]
const W=1920,H=1080
const result=execFileSync('ffmpeg',['-v','error','-i',file,'-vf','select='+frames.map(f=>'eq(n\\,'+f+')').join('+')+',format=gray','-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'],{maxBuffer:W*H*frames.length+1024})
assert.equal(result.length,W*H*frames.length)
const image=Object.fromEntries(frames.map((f,i)=>[f,result.subarray(i*W*H,(i+1)*W*H)]))
function sample(buf,x,y){
  let i=Math.floor(x),j=Math.floor(y),k=i+j*W,u=x-i,v=y-j
  return (buf[k]*(1-u)+buf[k+1]*u)*(1-v)+(buf[k+W]*(1-u)+buf[k+W+1]*u)*v
}
// Match the mountain ridges or the tops of the trunks, above the fox and snow.
function score(a,b,s,x,y){
  let err=0,n=0
  for(let j=40;j<280;j+=4)for(let i=64;i<1536;i+=4){
    // Measure the opening move on the two groups of sharp birches.
    // The soft forest slides more slowly on the other side of the gap.
    if(a===0 && (i<120 || (i>395 && i<1180) || i>1330))continue
    let u=(i-959.5)*s+959.5+x,v=(j-539.5)*s+539.5+y
    if(u<0||u>=W-1||v<0||v>=H-1)continue
    err+=Math.min(30,Math.abs(sample(image[b],u,v)-image[a][j*W+i]))
    n++
  }
  return err/n
}
// In the opening shot both the scale and the lateral position change.
// Search for them together, then refine the match below a pixel.
function opening(){
  let best=Infinity,pan=0,growth=0
  function scan(x0,x1,dx,g0,g1,dg){
    for(let x=x0;x<=x1;x+=dx)for(let g=g0;g<=g1;g+=dg){
      const error=score(0,143,1+g/100,x,0)
      if(error<best){best=error;pan=x;growth=g}
    }
  }
  scan(0,120,2,0,8,.25)
  scan(pan-3,pan+3,.1,growth-.4,growth+.4,.01)
  scan(pan-.2,pan+.2,.01,growth-.02,growth+.02,.001)
  console.log(0,143,'pan',(pan/19.2).toFixed(3)+'%','zoom',growth.toFixed(3)+'%','mean luma error',best.toFixed(3))
  assert.ok(Math.abs(pan/19.2-3.5)<.05 && Math.abs(growth-4)<.05)
}
opening()
function match(a,b,target){
  const shift=a!==445
  let best=Infinity,at=0
  function scan(start,end,step){
    for(let i=start;i<=end;i+=step){
      const err=shift?score(a,b,1,i,0):score(a,b,1+i/100,0,0)
      if(err<best){best=err;at=i}
    }
  }
  if(shift){scan(-270,220,1);scan(at-1,at+1,.05)}
  else{scan(4,9,.05);scan(at-.06,at+.06,.001)}
  const value=shift?at/19.2:at
  console.log(a,b,shift?'pan':'zoom',value.toFixed(3)+'%', 'mean luma error',best.toFixed(3))
  assert.ok(Math.abs(value-target)<.05)
}
for(const m of [[144,168,-.8],[144,192,-4.5],[144,245,-13],[383,419,5],[383,444,10.5],[445,628,6]])match(...m)

const meta=JSON.parse(execFileSync('ffprobe',['-v','error','-show_frames','-show_entries','stream=time_base,codec_name,width,height,pix_fmt,avg_frame_rate,duration_ts:frame=pts','-of','json',file]))
assert.equal(meta.streams.length,1)
const stream=meta.streams[0]
assert.deepEqual([stream.codec_name,stream.width,stream.height,stream.pix_fmt],['h264',1920,1080,'yuv420p'])
assert.equal(meta.frames.length,629)
const [num,den]=stream.time_base.split('/').map(Number)
assert.equal(stream.avg_frame_rate,'60/1')
assert.equal(stream.duration_ts*num*60,629*den)
meta.frames.forEach(({pts},i)=>assert.equal(pts*num*60,i*den))

// Compare consecutive pictures in the encoded sequence, independent of the animation keys.
const pixels=240*135
const sequence=execFileSync('ffmpeg',['-v','error','-xerror','-i',file,'-vf','scale=240:135:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],{maxBuffer:630*pixels})
assert.equal(sequence.length,629*pixels)
const changes=[]
for(let f=1;f<=628;f++){
  let total=0
  for(let i=pixels*f;i<pixels*(f+1);i++)total+=Math.abs(sequence[i]-sequence[i-pixels])
  changes.push({f,d:total/pixels})
}
const start=changes.filter(({f})=>f>144&&f<=168)
const cuts=changes.sort((a,b)=>b.d-a.d).slice(0,3).map(({f})=>f).sort((a,b)=>a-b)
console.log('First 24 changes in shot 2',start.filter(({d})=>d>0).length,'nonzero')
assert.ok(start.every(({d})=>d>0))
assert.deepEqual(cuts,[144,275,445])
console.log('Verified 629 frames at 60 fps, one silent H.264 stream and cuts at',cuts)
