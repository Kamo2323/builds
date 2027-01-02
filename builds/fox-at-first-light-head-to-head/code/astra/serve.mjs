import http from 'node:http'
import fs from 'node:fs'
import {spawn} from 'node:child_process'
import {createHash} from 'node:crypto'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const port=Number(process.env.PORT||8274)
let busy=false
const server=http.createServer(async(req,res)=>{
  const reply=(msg='',status=200)=>{res.statusCode=status;res.end(msg)}
  try{
    if(req.headers.host!=='127.0.0.1:'+port && req.headers.host!=='localhost:'+port)return reply('localhost only',403)
    let {pathname:path,searchParams:q}=new URL(req.url,'http://127.0.0.1')
    if(req.method==='POST'){
      if(req.headers.origin!=='http://'+req.headers.host)return reply('origin',403)
      let chunks=[],n=0
      for await(let b of req){n+=b.length;if(n>9000000)throw Error('oversize');chunks.push(b)}
      let b=Buffer.concat(chunks)
      if(path==='/log'){console.log(new Date().toISOString(),b.toString().slice(0,4000));return reply()}
      let f=Number(q.get('f'))
      if(!Number.isInteger(f)||f<0||f>628)return reply('frame',400)
      if(path==='/test'){
        fs.writeFileSync('out/test'+f+'.jpg',b);console.log('test',f);return reply()
      }
      return reply('unknown POST',400)
    }
    if(path==='/')path='/index.html'
    if(!/^\/(maps\/)?[a-zA-Z0-9_-]+\.(mjs|html|wgsl|bin|png)$/.test(path)||!fs.existsSync('.'+path))return reply('missing',404)
    const type={mjs:'text/javascript',html:'text/html',wgsl:'text/plain',png:'image/png',bin:'application/octet-stream'}[path.split('.').pop()]
    res.writeHead(200,{'Content-Type':type,'Cache-Control':'no-store'})
    fs.createReadStream('.'+path).pipe(res)
  }catch(e){console.error(e);reply(e.message,500)}
})
server.listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+port))

// One frame in flight. Acknowledge it only when the encoder accepts the pixels.
server.on('upgrade',(req,socket)=>{
  const key=req.headers['sec-websocket-key']
  if(busy||req.url!='/frames'||!key||!['localhost:'+port,'127.0.0.1:'+port].includes(req.headers.host)||req.headers.origin!=='http://'+req.headers.host){
    socket.destroy()
    return
  }
  busy=true
  const accept=createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64')
  socket.setNoDelay(true)
  socket.write(['HTTP/1.1 101 Switching Protocols','Upgrade: websocket','Connection: Upgrade','Sec-WebSocket-Accept: '+accept,'',''].join('\r\n'))
  const encoder=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','60','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','fast','-threads','4','-crf','14','-movflags','+faststart','out/export.mp4'],{stdio:['pipe','ignore','inherit']})
  let count=0,used=0,remaining=0,offset=0,mask,header=Buffer.alloc(0)
  const frame=Buffer.allocUnsafe(1920*1080*4)
  function send(text){
    if(!socket.destroyed)socket.write(Buffer.concat([Buffer.from([129,text.length]),Buffer.from(text)]))
  }
  function abort(error){
    if(error)console.error(error.message)
    socket.destroy()
    if(encoder.exitCode===null&&count<629)encoder.kill('SIGTERM')
  }
  socket.on('error',abort)
  socket.on('close',()=>abort())
  encoder.stdin.on('error',abort)
  encoder.on('error',abort)
  encoder.on('close',code=>{
    busy=false
    if(code===0&&count===629){
      fs.renameSync('out/export.mp4','out/film.mp4')
      console.log(new Date().toISOString(),'Film saved')
      send('done')
      socket.end(Buffer.from([136,0]))
    }else{
      console.log('Recording ended after',count,'frames')
      socket.destroy()
    }
  })
  socket.on('data',chunk=>{
    if(header.length){chunk=Buffer.concat([header,chunk]);header=Buffer.alloc(0)}
    let i=0
    while(i<chunk.length){
      if(remaining===0){
        if(i+2>chunk.length){header=chunk.subarray(i);return}
        const op=chunk[i]&15,size=chunk[i+1]&127
        if(op===8)return abort()
        if((op!==0&&op!==2)||!(chunk[i+1]&128))return abort(Error('Expected masked binary data'))
        const h=size<126?2:size===126?4:10
        if(i+h+4>chunk.length){header=chunk.subarray(i);return}
        remaining=size<126?size:size===126?chunk.readUInt16BE(i+2):Number(chunk.readBigUInt64BE(i+2))
        if(remaining+used>frame.length||remaining===0)return abort(Error('Invalid frame size'))
        mask=chunk.subarray(i+h,i+h+4)
        offset=0;i+=h+4
      }
      const n=Math.min(remaining,chunk.length-i)
      for(let j=0;j<n;j++)frame[used+j]=chunk[i+j]^mask[(j+offset)&3]
      i+=n;used+=n;remaining-=n;offset+=n
      if(used===frame.length){
        socket.pause()
        encoder.stdin.write(frame,err=>{
          if(err)return abort(err)
          used=0
          if(count%30===0)console.log(new Date().toISOString(),'encoded',count)
          if(++count===629)encoder.stdin.end()
          else{send(String(count));socket.resume()}
        })
        return
      }
    }
  })
})
