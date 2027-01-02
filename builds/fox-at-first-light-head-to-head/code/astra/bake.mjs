import {crust} from './crust.mjs'
import {Layer,Plate} from './raster.mjs'
import {range} from './range.mjs'
import {grove,golden,birches} from './grove.mjs'
import {snow} from './light.mjs'
import {impressions} from './impressions.mjs'
import {timber} from './timber.mjs'

function landscape(name){
  const wide=name==='range'
  const far=new Plate(2560,800,wide?1.25:1)
  const middle=new Layer(800,1),close=new Layer(),birch=new Layer()
  if(wide){
    range(far,middle,close)
    golden(birch)
  }else grove(far,middle,close,birch,name==='catch')
  far.save(name+'Sky')
  middle.save(name+'Stand')
  close.save(name+'Mid')
  birch.save(name+'Birch')
  timber(name)
  console.log(name,'depth layers')
}
function ground(name){
  const p=new Layer(1200)
  snow(p,name)
  crust(p,name)
  p.save(name+'Snow')
}
if(!process.argv[2]||process.argv[2]==='impressions')impressions()
for(let name of ['range','wood','catch']){
  if(process.argv[2]==='timber'){
    timber(name)
    continue
  }
  if(process.argv[2]==='bark'){
    const bark=new Layer()
    if(name==='range')golden(bark)
    else birches(bark,name==='catch')
    bark.save(name+'Birch')
    continue
  }
  if(process.argv[2]&&process.argv[2]!==name)continue
  if(process.argv[3]!=='ground')landscape(name)
  if(process.argv[3]!=='distance')ground(name)
}
