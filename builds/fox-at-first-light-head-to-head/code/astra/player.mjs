import {makeEngine,report} from './engine.mjs'
const canvas=document.querySelector('canvas'),status=document.querySelector('output')
const args=new URLSearchParams(location.search)
const tick=()=>new Promise(requestAnimationFrame)
async function post(path,body){
  const res=await fetch(path,{method:'POST',body})
  if(!res.ok)throw Error('Export stopped. '+await res.text())
}
function fail(error){
  status.textContent=error.message||String(error)
  report(error.stack||status.textContent)
}
window.addEventListener('error',e=>fail(e.error||e.message))
async function main(){
  const {render,wait}=await makeEngine(canvas)
  status.textContent=''
  if(args.has('test')){
    const plate=new OffscreenCanvas(1920,1080),ctx=plate.getContext('2d')
    for(let n of args.get('test').split(',')){
      const buffer=await render(Number(n),true)
      ctx.putImageData(new ImageData(new Uint8ClampedArray(buffer),1920,1080),0,0)
      await post('/test?f='+n,await plate.convertToBlob({type:'image/jpeg',quality:.975}))
    }
    await report('Test complete')
    return
  }
  if(args.has('record')){
    const stream=new WebSocket('ws://'+location.host+'/frames')
    await new Promise((resolve,reject)=>{
      let f=0
      const next=async()=>{
        try{stream.send(await render(f,true))}
        catch(error){stream.close();reject(error)}
      }
      stream.onopen=next
      stream.onmessage=e=>{
        if(e.data==='done'&&f===628){resolve();return}
        if(Number(e.data)!==++f){stream.close();reject(Error('Frame sequence mismatch'));return}
        next()
      }
      stream.onclose=()=>reject(Error('Connection closed at frame '+f))
      stream.onerror=()=>reject(Error('Cannot open the local recorder.'))
    })
    await report('Recording complete')
    return
  }
  if(args.has('bench')){
    for(let i=0;i<24;i++){render(i);if(i%3===2)await wait()}
    await wait()
    const begin=performance.now()
    for(let i=0;i<629;i++){
      render(i)
      if(i%3===2)await wait()
    }
    await wait()
    const elapsed=performance.now()-begin
    await report('Throughput '+(629000/elapsed).toFixed(2)+' fps in '+elapsed.toFixed(1)+' ms')
    const start=await tick()
    let last=start,n=0,frames=new Set()
    while(last-start<629000/60){
      let f=Math.min(628,Math.round((last-start)*.06))
      render(f);frames.add(f);n++
      last=await tick()
    }
    await wait()
    await report('Live '+(1000*n/(last-start)).toFixed(2)+' fps | '+frames.size+' distinct frames | '+n+' callbacks in '+(last-start).toFixed(2)+' ms')
    return
  }
  let f=Number(args.get('frame')||0),running=!args.has('frame'),start=0,drawn=-1
  function loop(t){
    if(!start)start=t-f*1000/60
    if(running)f=Math.round((t-start)*.06)%629
    if(f!==drawn){render(f);drawn=f}
    requestAnimationFrame(loop)
  }
  function toggle(){running=!running;start=0}
  canvas.addEventListener('click',toggle)
  addEventListener('keydown',e=>{
    if(e.code==='Space'){e.preventDefault();toggle()}
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){running=false;f=(f+(e.key==='ArrowRight'?1:628))%629}
    if(e.key==='Home'){start=0;f=0}
    if(e.key==='f')document.fullscreenElement?document.exitFullscreen():canvas.requestFullscreen()
  })
  requestAnimationFrame(loop)
}
main().catch(fail)
