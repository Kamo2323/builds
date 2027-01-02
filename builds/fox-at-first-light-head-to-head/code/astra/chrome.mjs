import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {mkdtempSync,rmSync} from 'node:fs'
import {fileURLToPath} from 'node:url'

process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const mode=process.argv[2]
if(!/^(bench|record|test=\d+(,\d+)*)$/.test(mode))throw Error('Use bench, record or test=0,207,628')
const profile=mkdtempSync(process.cwd()+'/.fox-chrome-')
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const port=process.env.PORT||8274
const server=spawn(process.execPath,['serve.mjs'],{stdio:['ignore','pipe','inherit']})
let browser
async function stop(child){
  if(!child||!child.pid||child.exitCode!==null||child.signalCode)return
  const exit=once(child,'exit')
  child.kill('SIGTERM')
  await exit
  // A Chrome helper can keep the stderr pipe open after the browser exits.
  child.stderr?.destroy()
  child.stdout?.destroy()
}
try{
  await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('Job timed out')),mode==='record'?480000:90000)
    timer.unref()
    for(const sig of ['SIGINT','SIGTERM'])process.on(sig,()=>reject(Error('Interrupted')))
    server.on('exit',()=>reject(Error('Local server exited')))
    server.stdout.setEncoding('utf8')
    server.stdout.on('data',msg=>{
      process.stdout.write(msg)
      if(!browser&&msg.includes('127.0.0.1:')){
        browser=spawn(chrome,['--headless=new','--enable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--window-size=1920,1080','--user-data-dir='+profile,'http://127.0.0.1:'+port+'/?'+mode],{stdio:['ignore','ignore','pipe']})
        browser.stderr.setEncoding('utf8')
        browser.stderr.on('data',line=>{if(/FATAL|WebGPU|crash|gpu_init/i.test(line))process.stderr.write(line)})
        browser.on('error',reject)
        browser.on('exit',()=>reject(Error('Chrome exited')))
      }
      if(/Test complete|Film saved|Live [0-9.]+ fps/.test(msg))resolve()
      if(/Error:|Recording ended after|cannot open|unavailable/i.test(msg))reject(Error(msg))
    })
  })
}finally{
  await stop(browser)
  await stop(server)
  rmSync(profile,{recursive:true,force:true,maxRetries:3})
}
