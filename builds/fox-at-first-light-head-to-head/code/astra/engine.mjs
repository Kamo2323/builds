import {snowSystem} from './snow.mjs'
import {buildModel} from './model.mjs'
import {pose,camera,views} from './motion.mjs'
import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,atan2,clamp,mix,ramp,add,sub,times,ma,dot,unit,lerp,cross,rad,sample,curve,basis,along,vector,point,compose,seed} from './math.mjs'
export const report=msg=>{console.log(msg);return fetch('/log',{method:'POST',body:String(msg)})}
function data(f,p,volume,fx){
  const scene=new Float32Array(37*4)
  const snow=ramp(223,230,f)*ramp(360,332,f)
  scene.set([p.x,p.g,p.s,p.elevation,f,p.shot,p.blink,snow,...camera(f)])
  scene.set(views(f).flat(),33*4)
  let k=12
  scene.set([(p.hip[1]+p.g)/p.s,volume?1:0,cos(p.yaw*rad),sin(p.yaw*rad)],k)
  k+=4
  const node=(part,t)=>p.world(p.bone(part,t)[0])
  const shells=[[p.hip,72],[p.spine,68],[p.shoulder,76],[p.head,48],[p.tail[1],43],[p.tail[2],51],[p.tail[3],47],
    [node('neck',.54),53],[lerp(p.head,p.nose,.63),25],[lerp(p.tail[3],p.tail[4],.67),31]]
  for(let leg of ['leg0-1','leg01','leg1-1','leg11'])shells.push([node(leg,.47),25])
  let crest=470
  for(let [q,r] of shells){
    crest=max(crest,(q[1]+p.g)/p.s+r+83)
    scene.set([(q[0]-p.x)/p.s,(q[1]+p.g)/p.s,q[2]/p.s,r],k)
    k+=4
  }
  scene[11]=crest
  if(fx.contactStart>fx.behind){
    const i=16*fx.behind,v=fx.vertices
    scene.set([v[i],v[i+1],v[i+4]/360,25*ramp(294,300,f)],k)
  }
  k=12+16*4
  const ao=(a,r,w)=>{
    let h=max(0,a[1]+p.g)
    scene.set([a[0],(p.g+p.elevation*a[2])*2.83,r*p.s+h*.37,w*clamp(1-h/(p.s*r*2.15))],k);k+=4
  }
  for(let paw of p.contact)ao(paw,63,1.08)
  for(let a of [p.hip,p.spine,p.shoulder,p.head,p.nose])ao(a,184,.72)
  for(let a of p.tail)ao(a,103,.82)
  return scene
}
export async function makeEngine(canvas){
  const W=1920,H=1080,format='rgba8unorm'
  if(!navigator.gpu)throw Error('Open the page on localhost in a browser with WebGPU.')
  const adapter=await navigator.gpu.requestAdapter({powerPreference:'high-performance'})
  if(!adapter)throw Error('The browser could not open a GPU adapter.')
  const gpu=await adapter.requestDevice(),queue=gpu.queue
  gpu.onuncapturederror=e=>{report(e.error.message);throw e.error}
  const ctx=canvas.getContext('webgpu')
  ctx.configure({device:gpu,format,alphaMode:'opaque',usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.COPY_SRC})
  const model=buildModel()
  // Four spatial coefficients per probe. The remaining slice holds the
  // change in illumination on the snow directly underneath the animal.
  const [nx,ny,nz]=[32,16,14]
  const grid='const GRID=vec3u('+[nx,ny,nz].join(',')+');\n'
  const code=grid+(await Promise.all(['dawn.wgsl','powder.wgsl','bounce.wgsl'].map(async name=>(await fetch(name)).text()))).join('\n')
  const shader=gpu.createShaderModule({code})
  const diagnostics=await shader.getCompilationInfo()
  if(diagnostics.messages.length)throw Error(diagnostics.messages.map(m=>m.lineNum+' '+m.message).join('\n'))
  const allocate=(usage,data)=>{
    let buf=gpu.createBuffer({size:data.byteLength,usage:usage|GPUBufferUsage.COPY_DST})
    queue.writeBuffer(buf,0,data)
    return buf
  }
  const skin=allocate(GPUBufferUsage.VERTEX,model.skin),indices=allocate(GPUBufferUsage.INDEX,model.indices),fur=allocate(GPUBufferUsage.VERTEX,model.fur)
  const uniforms=allocate(GPUBufferUsage.UNIFORM,new Float32Array(37*4)),rig=allocate(GPUBufferUsage.STORAGE,model.bones)
  const both=GPUShaderStage.VERTEX|GPUShaderStage.FRAGMENT
  const layout=gpu.createBindGroupLayout({entries:[
    {binding:0,visibility:both,buffer:{type:'uniform'}},
    {binding:1,visibility:GPUShaderStage.VERTEX,buffer:{type:'read-only-storage'}},
    {binding:2,visibility:both,sampler:{type:'filtering'}},
    {binding:3,visibility:both,texture:{sampleType:'float'}},
    ...[4,5,6,7,8,9,10].map(binding=>({binding,visibility:both,texture:{sampleType:'float'}})),
    {binding:11,visibility:both,texture:{sampleType:'float',viewDimension:'3d'}}]})
  const castLayout=gpu.createPipelineLayout({bindGroupLayouts:[layout]})
  const sun=gpu.createTexture({size:[1024,1024],format:'depth32float',usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING}).createView()
  const mist=gpu.createTexture({size:[640,360],format:'rgba16float',
    usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING}).createView()
  const shadowLayout=gpu.createBindGroupLayout({entries:[
    {binding:0,visibility:GPUShaderStage.FRAGMENT,texture:{sampleType:'depth'}},
    {binding:1,visibility:GPUShaderStage.FRAGMENT,sampler:{type:'comparison'}},
    {binding:2,visibility:GPUShaderStage.FRAGMENT,texture:{sampleType:'float'}}
  ]})
  const shadowSet=gpu.createBindGroup({layout:shadowLayout,entries:[
    {binding:0,resource:sun},
    {binding:2,resource:mist},
    {binding:1,resource:gpu.createSampler({compare:'less-equal',minFilter:'linear',magFilter:'linear'})}
  ]})
  const root=gpu.createPipelineLayout({bindGroupLayouts:[layout,shadowLayout]})
  async function load(name){
    const file=await fetch('maps/'+name+'.png')
    if(!file.ok)throw Error('Missing map '+name+'. Run node bake.mjs.')
    const pic=await createImageBitmap(await file.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'premultiply'})
    const tex=gpu.createTexture({size:[pic.width,pic.height],format,usage:GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.COPY_DST|GPUTextureUsage.RENDER_ATTACHMENT})
    queue.copyExternalImageToTexture({source:pic},{texture:tex,premultipliedAlpha:true},[pic.width,pic.height])
    pic.close()
    return tex.createView()
  }
  const imprints=await load('Impressions')
  const samples=new Float32Array(32*8)
  function fibonacci(i,phase){
    const y=(i+.5)/16-1,r=sqrt(1-y*y),a=2.39996323*i+phase
    return [r*cos(a),y,r*sin(a),0]
  }
  for(let i=0;i<32;i++){
    samples.set(fibonacci(i,.457),8*i)
    samples.set(fibonacci((i*13+7)%32,2.1),8*i+4)
  }
  const rays=allocate(GPUBufferUsage.UNIFORM,samples)
  const probes=gpu.createTexture({size:[nx,ny,nz*4+1],dimension:'3d',format:'rgba16float',
    usage:GPUTextureUsage.STORAGE_BINDING|GPUTextureUsage.TEXTURE_BINDING}).createView()
  const tracer=await gpu.createComputePipelineAsync({layout:'auto',compute:{module:shader,entryPoint:'pathTrace'}})
  const traceSet=gpu.createBindGroup({layout:tracer.getBindGroupLayout(1),entries:[
    {binding:0,resource:sun},{binding:3,resource:{buffer:rays}},{binding:4,resource:probes}
  ]})
  const linear=gpu.createSampler({minFilter:'linear',magFilter:'linear',addressModeU:'repeat'})
  const sets=[],radiance=[]
  for(const name of ['wood','range','catch']){
    const [ground,sky,stand,mid,birch,trees,light]=await Promise.all(['Snow','Sky','Stand','Mid','Birch','Timber','Light'].map(suffix=>load(name+suffix)))
    const resources=[{buffer:uniforms},{buffer:rig},linear,ground,light,sky,stand,mid,birch,imprints,trees,probes]
    sets.push(gpu.createBindGroup({layout,entries:resources.map((resource,binding)=>({binding,resource}))}))
    radiance.push(gpu.createBindGroup({layout:tracer.getBindGroupLayout(0),
      entries:[0,2,3,4].map(binding=>({binding,resource:resources[binding]}))}))
  }
  const msaa=4
  const attachment=(format)=>gpu.createTexture({size:[W,H],format,sampleCount:msaa,usage:GPUTextureUsage.RENDER_ATTACHMENT}).createView()
  // Keep the energy of sunlit guard hairs and powder until after the lens
  // integrates the samples. The display transform happens only once.
  const sceneFormat='rgb10a2unorm'
  const color=attachment(sceneFormat),depth=attachment('depth24plus')
  const attributes=[0,1,2,3].map(shaderLocation=>({shaderLocation,offset:shaderLocation*16,format:'float32x4'}))
  const caster=await gpu.createRenderPipelineAsync({
    layout:castLayout,
    vertex:{module:shader,entryPoint:'sunView',buffers:[{arrayStride:64,stepMode:'vertex',attributes}]},
    depthStencil:{format:'depth32float',depthWriteEnabled:true,depthCompare:'less'}
  })
  function pipe(vertex,fragment,stepMode,alpha=false){
    return gpu.createRenderPipelineAsync({
      layout:root,
      vertex:{module:shader,entryPoint:vertex,buffers:stepMode?[{arrayStride:64,stepMode,attributes}]:[]},
      fragment:{module:shader,entryPoint:fragment,targets:[{format:sceneFormat,blend:alpha?{color:{srcFactor:'src-alpha',dstFactor:'one-minus-src-alpha'},alpha:{srcFactor:'zero',dstFactor:'one'}}:undefined}]},
      multisample:{count:msaa},
      depthStencil:{format:'depth24plus',depthWriteEnabled:!alpha&&!!stepMode,depthCompare:alpha?'less-equal':'less'}
    })
  }
  const background=await pipe('backVertex','back'),surface=await pipe('skinVertex','finish','vertex'),strands=await pipe('coatVertex','finish','instance')
  const snow=snowSystem(model),sprites=allocate(GPUBufferUsage.VERTEX,new Float32Array(16*24000))
  const spray=await pipe('sprayVertex','flake','instance',true)
  const pit=await pipe('sprayVertex','impact','instance',true)
  const air=await pipe('airVertex','scatterSnow',null,true)
  const addDensity={srcFactor:'one',dstFactor:'one',operation:'add'}
  const volume=await gpu.createRenderPipelineAsync({
    layout:castLayout,
    vertex:{module:shader,entryPoint:'sprayVertex',buffers:[{arrayStride:64,stepMode:'instance',attributes}]},
    fragment:{module:shader,entryPoint:'deposit',targets:[{format:'rgba16float',
      blend:{color:addDensity,alpha:addDensity}}]}
  })
  const optics=gpu.createShaderModule({code:await(await fetch('lens.wgsl')).text()})
  const haloFormat='rgba16float'
  const target=(w,h,f)=>gpu.createTexture({size:[w,h],format:f,usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING}).createView()
  const exposed=target(W,H,sceneFormat),halo=target(480,270,haloFormat)
  const filter=gpu.createSampler({minFilter:'linear',magFilter:'linear'})
  async function lens(entryPoint,resources,destination=format){
    const pipe=await gpu.createRenderPipelineAsync({
      layout:'auto',vertex:{module:optics,entryPoint:'vertex'},fragment:{module:optics,entryPoint,targets:[{format:destination}]}
    })
    const group=gpu.createBindGroup({layout:pipe.getBindGroupLayout(0),entries:resources.map((resource,binding)=>({binding,resource}))})
    return (encoder,view)=>{
      const pass=encoder.beginRenderPass({colorAttachments:[{view,loadOp:'clear',storeOp:'store'}]})
      pass.setPipeline(pipe);pass.setBindGroup(0,group);pass.draw(3);pass.end()
    }
  }
  const scatter=await lens('diffusion',[exposed,filter],haloFormat)
  const expose=await lens('finish',[exposed,filter,halo])
  let readback
  function render(f,save=false){
    const p=pose(f),m=model.matrices(p,f),fx=snow(f,p,m)
    queue.writeBuffer(sprites,0,fx.vertices)
    queue.writeBuffer(rig,0,m)
    const clouds=fx.count-fx.cloudStart
    queue.writeBuffer(uniforms,0,data(f,p,clouds,fx))
    const tex=ctx.getCurrentTexture(),encoder=gpu.createCommandEncoder()
    const catchVisible=f>=289
    const light=encoder.beginRenderPass({colorAttachments:[],depthStencilAttachment:{view:sun,depthLoadOp:'clear',depthClearValue:1,depthStoreOp:'store'}})
    light.setPipeline(caster)
    light.setBindGroup(0,sets[p.shot===3?1:p.shot]);light.setVertexBuffer(0,skin);light.setIndexBuffer(indices,'uint32')
    light.drawIndexed(catchVisible?model.indices.length:model.voleStart)
    light.end()
    const trace=encoder.beginComputePass()
    trace.setPipeline(tracer)
    trace.setBindGroup(0,radiance[p.shot===3?1:p.shot])
    trace.setBindGroup(1,traceSet)
    trace.dispatchWorkgroups(nx/4,ny/4,nz/2)
    trace.end()
    if(clouds){
      const density=encoder.beginRenderPass({colorAttachments:[{view:mist,
        clearValue:[0,0,0,0],loadOp:'clear',storeOp:'store'}]})
      density.setPipeline(volume)
      density.setBindGroup(0,sets[p.shot===3?1:p.shot])
      density.setVertexBuffer(0,sprites)
      density.draw(6,clouds,0,fx.cloudStart)
      density.end()
    }
    const pass=encoder.beginRenderPass({
      colorAttachments:[{view:color,resolveTarget:exposed,loadOp:'clear',clearValue:[0,0,0,1],storeOp:'discard'}],
      depthStencilAttachment:{view:depth,depthLoadOp:'clear',depthClearValue:1,depthStoreOp:'discard'}
    })
    pass.setBindGroup(0,sets[p.shot===3?1:p.shot])
    pass.setBindGroup(1,shadowSet)
    pass.setPipeline(background);pass.draw(3)
    pass.setPipeline(spray);pass.setVertexBuffer(0,sprites);pass.draw(6,fx.behind)
    pass.setPipeline(surface);pass.setVertexBuffer(0,skin);pass.setIndexBuffer(indices,'uint32')
    pass.drawIndexed(catchVisible?model.indices.length:model.voleStart)
    pass.setPipeline(strands);pass.setVertexBuffer(0,fur)
    pass.draw(3,catchVisible?model.fur.length/16:model.hairStart)
    pass.setVertexBuffer(0,sprites)
    if(fx.contactStart>fx.behind){
      pass.setPipeline(pit)
      pass.draw(6,1,0,fx.behind)
    }
    pass.setPipeline(spray)
    pass.draw(6,fx.airStart-fx.contactStart,0,fx.contactStart)
    if(clouds){
      pass.setPipeline(air)
      pass.setScissorRect(...fx.bounds)
      pass.draw(3,4)
      pass.setScissorRect(0,0,W,H)
      pass.setPipeline(spray)
    }
    pass.draw(6,fx.cloudStart-fx.airStart,0,fx.airStart)
    pass.end()
    scatter(encoder,halo)
    expose(encoder,tex.createView())
    if(save){
      readback??=gpu.createBuffer({size:W*H*4,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ})
      encoder.copyTextureToBuffer({texture:tex},{buffer:readback,bytesPerRow:W*4},[W,H])
    }
    queue.submit([encoder.finish()])
    if(save)return readPixels()
  }
  async function readPixels(){
    await readback.mapAsync(GPUMapMode.READ)
    const b=readback.getMappedRange().slice(0)
    readback.unmap()
    return b
  }
  await report('GPU '+adapter.info.vendor+' '+adapter.info.architecture+' | '+model.strands+' hairs in '+model.fur.length/16+' segments, '+model.indices.length/3+' triangles')
  return {render,wait:()=>queue.onSubmittedWorkDone()}
}
