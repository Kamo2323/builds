import assert from 'node:assert/strict'
import {camera,landings,onGround,onScreen,pose,views} from './motion.mjs'
import {snowSystem} from './snow.mjs'
import {buildModel} from './model.mjs'

const model=buildModel(),weather=snowSystem(model)
assert.equal(model.fur.length%16,0)
assert.ok(model.fur.every(Number.isFinite))
assert.ok(model.skin.every(Number.isFinite))
const cuts=[]
const beats=new Set([0,39,65,91,104,143,144,184,189,194,207,214,219,224,244,274,275,293,302,311,340,365,419,444,445,505,550,628])
let before,maximum=0
const trail=[]
let peakCloud=0,peakGrains=0,markers=0
for(let f=0;f<=628;f++){
  const p=pose(f),matrix=model.matrices(p,f),particles=weather(f,p,matrix)
  const layers=views(f)
  const clearing=p.shot===1||p.shot===3
  const mark=layers[clearing?0:3]
  for(let i=0;i<3;i++)assert.ok(Math.abs(camera(f)[i]-mark[i])<.001)
  for(const [x,y,s] of layers){
    assert.ok((-960-x)/s+960>-320 && (960-x)/s+960<2240)
    assert.ok((-540-y)/s+540>-60)
  }
  if(f===444)assert.ok(layers[3][0]-layers[0][0]>100)
  if(f===274)assert.ok(layers[0][0]-layers[3][0]>50)
  if(p.shot!==before)cuts.push(f)
  before=p.shot
  assert.ok(matrix.every(Number.isFinite))
  assert.ok(particles.vertices.every(Number.isFinite))
  assert.equal(particles.count*16,particles.vertices.length)
  // The field and fur render at different depths. The hollow must only
  // enter the depth-tested pass, and optical density only the volume pass.
  const {vertices:v,behind,contactStart,airStart,cloudStart,count,bounds}=particles
  assert.ok(behind<=contactStart && contactStart<=airStart && airStart<=cloudStart && cloudStart<=count)
  assert.equal(contactStart-behind,Number(f>=224 && f<445))
  if(contactStart>behind){
    const o=behind*16
    assert.equal(v[o+3],11)
    const [x,y]=onScreen(f,...(f<275?onGround(224,1453,978):[1331,813]))
    assert.ok(Math.hypot(v[o]-x,v[o+1]-y)<.001)
  }
  const [x0,y0,w,h]=bounds
  assert.ok(x0>=0 && y0>=0 && x0+w<=1920 && y0+h<=1080)
  assert.equal(w>0 && h>0,count>cloudStart)
  let grains=0,prints=0
  for(let i=0;i<count;i++){
    const o=i*16,type=v[o+3]
    assert.equal(type===1,i>=cloudStart)
    if(type===0)grains++
    if(type===3)prints++
    if(type===1){
      const r=Math.max(v[o+4],v[o+5])
      assert.ok(v[o]+r+5>=x0 && v[o]-r-5<=x0+w && v[o+1]+r+5>=y0 && v[o+1]-r-5<=y0+h)
    }
  }
  if(f>=445){
    assert.equal(prints,4+4*landings.filter(t=>t<=f).length)
    if(landings.includes(f)){
      assert.equal(prints,markers+(f===445?8:4))
      trail.push(prints)
      markers=prints
    }
    if(landings.includes(f-4))assert.ok(count-cloudStart>=25 && grains>=160)
  }
  peakCloud=Math.max(peakCloud,count-cloudStart)
  peakGrains=Math.max(peakGrains,grains)
  maximum=Math.max(maximum,particles.count)
  if(f>=91&&f<=104)assert.ok(p.bone('skull')[1][2]>.99)
  if(f===444)assert.ok(p.bone('skull')[1][2]<-.9 && p.yaw>225)
  if(f===239||f===293||f===340){
    let edge=0,cloud=0
    const v=particles.vertices
    for(let i=particles.behind*16;i<v.length;i+=16){
      if(v[i+3]>1||v[i+9]===0||v[i+7]<.03)continue
      if(v[i]>1900&&v[i]<1920&&v[i+1]<1000)edge++
      if(v[i+3]===1&&v[i]>576&&v[i]<1152&&v[i+1]-v[i+4]*.5<402)cloud++
    }
    if(f===340)assert.ok(cloud>0)
    else assert.ok(edge>0)
  }
  // Deposited snow remains attached through the turn, then travels freely.
  if([65,311,340,380,445,628].includes(f)){
    const v=particles.vertices
    let attached=0,released=0,breath=0,prints=0,banks=[]
    for(let i=0;i<v.length;i+=16){
      if(v[i+3]===7){if(v[i+9]===0)attached++;else released++}
      if(v[i+3]===2)breath++
      if(v[i+3]===3)prints++
      if(v[i+3]===5)banks.push(v[i+2])
    }
    if(f===65)assert.ok(breath>0)
    if(f===311)assert.ok(attached>300&&released===0)
    if(f===340)assert.ok(released>200)
    if(f===380)assert.equal(attached+released,0)
    if(f===445){
      assert.equal(banks.length,4)
      for(let i=0;i<4;i++)assert.ok(Math.abs(banks[i]-p.contact[i][2]/p.s-29)<.001)
    }
    if(f===628)assert.ok(prints>=32)
  }
  if(!beats.has(f))continue
  let left=1920,right=0,top=1080,bottom=0
  const mesh=model.fur
  for(let i=0;i<model.hairStart*16;i+=16){
    let idx=Math.floor(mesh[i+3]),a=mesh[i+3]-idx
    const length=Math.floor(-mesh[i+7])+Math.hypot(mesh[i+12],mesh[i+13],mesh[i+14])
    function transform(j,k){
      return length*matrix[j+k*4+3]+matrix[j+k]+matrix[j+k+4]*(mesh[i]+mesh[i+12])+matrix[j+k+8]*(mesh[i+1]+mesh[i+13])+matrix[j+k+12]*(mesh[i+2]+mesh[i+14])
    }
    const at=k=>transform(idx*16,k)*(1-a)+transform(idx*16+16,k)*a
    const height=at(1)
    if(height<1)continue
    let x=p.x+p.s*at(0),y=p.g+p.s*(p.elevation*at(2)-height)
    left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y)
  }
  console.log(f,'coat x',...( [left,right].map(n=>(n/19.2).toFixed(1)) ),'y',...[top,bottom].map(n=>(n/10.8).toFixed(1)))
  if(f===194)assert.ok(Math.abs(top/10.8-30)<1 && Math.abs(bottom/10.8-71)<1)
  if(f===207){
    assert.ok(Math.abs(left/19.2-36)<1 && Math.abs(right/19.2-64)<1)
    assert.ok(Math.abs(top/10.8-16)<1)
    for(const a of p.paws.slice(2))assert.ok(p.project(a)[1]-p.project(p.shoulder)[1]<180)
  }
  if(f===293)assert.ok(p.project(p.head)[1]>640 && p.project(p.nose)[1]<815)
  if(f===419)assert.ok(Math.abs(left/19.2-35)<1 && Math.abs(right/19.2-90)<1)
  if(f===444)assert.ok(Math.abs(left/19.2-27)<2 && Math.abs(right/19.2-63)<2)
  if(f===224){
    const [x,y]=p.project(p.nose)
    assert.ok(Math.abs(x/19.2-76)<2&&Math.abs(y/10.8-91)<2)
    for(const a of p.paws.slice(2))assert.ok(Math.abs(p.project(a)[1]-p.g)<6)
    const tip=p.project(p.tail.at(-1)),base=p.project(p.hip)
    assert.ok(Math.abs(tip[0]-base[0])<27 && base[1]-tip[1]>245)
  }
}
assert.deepEqual(cuts,[0,144,275,445])
assert.deepEqual(camera(143),[67.2,0,1.04,0])
assert.equal(camera(168)[0],-15.36)
assert.equal(camera(192)[0],-86.4)
assert.ok(Math.abs(camera(419)[0]-96)<.01)
assert.deepEqual(camera(274),[-249.6,0,1,1])
assert.deepEqual(camera(444),[201.6,0,1,2])
assert.equal(camera(628)[2],1.06)
console.log('Shot starts',cuts,'Peak sprite count',maximum)
console.log('Peak airborne kernels',peakCloud,'peak individual grains',peakGrains,'prints after each bound',trail.join(', '))
