// A narrow, same-origin bridge. The node owns all approvals and API credentials.
import net from "node:net"
import http from 'node:http'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'

const files = new Map([
  ['/', ['index.html', 'text/html; charset=utf-8']],
  ['/style.css', ['style.css', 'text/css; charset=utf-8']],
  ['/dashboard.js', ['dashboard.js', 'text/javascript; charset=utf-8']],
  ['/qrcode.js', ['qrcode.js', 'text/javascript; charset=utf-8']],
  ['/eclair.png', ['eclair.png', 'image/png']],
])
const headers = {
  'Cache-Control': 'private, no-store',
  'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
  'Referrer-Policy': 'no-referrer',
  'X-Frame-Options': 'DENY',
  'X-Content-Type-Options': 'nosniff',
  'Cross-Origin-Resource-Policy': 'same-origin'
}
const file = join(process.env.VIEW || '/view', 'status.json')
async function snapshot() {
  try {
    const data = JSON.parse(await readFile(file, 'utf8'))
    const age = Math.floor(Date.now()/1000)-data.time
    if (!Number.isFinite(age) || age < -30 || age > (data.phase==='download'?620:70)) return {phase:'stale'}
    return data
  } catch { return {phase:'starting'} }
}
const socketPath=join(process.env.VIEW || '/view','control.sock')
const ops=new Set(['invoice','received','address','preview','confirm'])
let active=false
function exchange(body) {
  return new Promise((resolve,reject)=>{
    const client=net.createConnection({path:socketPath})
    const parts=[]
    let length=0
    client.setTimeout(85000,()=>client.destroy(Error('timeout')))
    client.on('error',reject)
    client.on('connect',()=>{
      const frame=Buffer.alloc(4)
      frame.writeUInt32BE(body.length)
      client.write(Buffer.concat([frame,body]))
    })
    client.on('data',chunk=>{
      parts.push(chunk)
      length+=chunk.length
      if(length>64000)client.destroy(Error('too large'))
    })
    client.on('end',()=>{
      try {resolve(JSON.parse(Buffer.concat(parts).toString()))}
      catch {reject(Error('incomplete'))}
    })
  })
}
async function control(req,reply){
  const send=(status,body)=>reply(status,'application/json',JSON.stringify(body))
  const host=req.headers.host
  const allowed='https://'+host
  if(!host || req.headers.origin!==allowed || req.headers['x-eclair']!=='1' ||
     (req.headers['sec-fetch-site'] && req.headers['sec-fetch-site']!=='same-origin') ||
     req.headers['content-type']!=='application/json') return send(403,{error:'Use the private Umbrel HTTPS dashboard.'})
  const size=Number(req.headers['content-length'])
  if(!Number.isInteger(size) || size<2 || size>12000) return send(413,{error:'Request size is invalid.'})
  let request
  try {
    const parts=[]
    for await(const piece of req) parts.push(piece)
    request=JSON.parse(Buffer.concat(parts).toString())
    if(!ops.has(request?.op)) throw Error()
  } catch {return send(400,{error:'Unknown command.'})}
  if((await snapshot()).phase!=='online')return send(409,{error:'Wait for Eclair to come online.'})
  if(active)return send(409,{error:'Wait for the current operation to finish.'})
  active=true
  try {
    const data=await exchange(Buffer.from(JSON.stringify(request)))
    send(data.error?422:200,data)
  } catch {
    send(503,{error:'No response. Check Eclair and the payment history before retrying.'})
  } finally {active=false}
}
http.createServer({requestTimeout:15000,headersTimeout:12000},async (req,res)=>{
  const reply=(status,mime,body)=>{res.writeHead(status, {...headers,'Content-Type':mime}); res.end(req.method==='HEAD'?undefined:body)}
  if(req.method==='POST' && req.url==='/control')return control(req,reply)
  if (!['GET','HEAD'].includes(req.method)) return reply(405,'text/plain','Method not allowed')
  if (req.url==='/health') return reply(200,'text/plain','ok')
  if (req.url==='/status.json') return reply(200,'application/json',JSON.stringify(await snapshot()))
  const item=files.get(req.url)
  if (item) {
    try {return reply(200,item[1],await readFile(new URL(item[0],import.meta.url)))}
    catch {return reply(503,'text/plain','Unavailable')}
  }
  reply(404,'text/plain','Not found')
}).listen(Number(process.env.PORT || 8080),process.env.HOST || '0.0.0.0')
