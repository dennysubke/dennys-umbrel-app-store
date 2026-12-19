// Runs in the disposable official Immich server. Create tiny, distinct PNG fixtures.
const {randomBytes} = require('node:crypto')
const {crc32, deflateSync} = require('node:zlib')
const uint = (value) => {const bytes = Buffer.alloc(4); bytes.writeUInt32BE(value); return bytes}
function chunk(type, data) {
  const block = Buffer.concat([Buffer.from(type), data])
  return Buffer.concat([uint(data.length), block, uint(crc32(block))])
}
function photo(i) {
  const header = Buffer.concat([uint(160), uint(100), Buffer.from([8,2,0,0,0])])
  const row = Buffer.concat([Buffer.from([0]), Buffer.alloc(480, i * 13)])
  return new Blob([Buffer.from('89504e470d0a1a0a','hex'), chunk('IHDR',header),
    chunk('IDAT',deflateSync(Buffer.concat(Array(100).fill(row)))),chunk('IEND',Buffer.alloc(0))],
    {type:'image/png'})
}

async function setup() {
  const headers = {}
  async function api(path, body) {
    const json = body && !(body instanceof FormData)
    const result = await fetch('http://127.0.0.1:2283/api/'+path,{
      headers: json ? {...headers,'Content-Type':'application/json'} : headers,
      method: body ? 'POST' : 'GET', body: json ? JSON.stringify(body) : body,
    })
    if (!result.ok) throw Error(path+' returned '+result.status)
    return result.json()
  }
  const credentials = {email:'owner@example.org', password:randomBytes(24).toString('hex')}
  await api('auth/admin-sign-up',{...credentials,name:'Test owner'})
  headers.Authorization = 'Bearer '+(await api('auth/login',credentials)).accessToken
  const key = await api('api-keys',{name:'Kiosk',permissions:['asset.read','asset.view','album.read','person.read','tag.read']})
  const ids = []
  for (let i=0; i<17; i++) {
    const form = new FormData()
    const taken = new Date(Date.UTC(2008+i,5,10)).toISOString()
    form.set('assetData',photo(i),'test-'+i+'.png')
    form.set('fileCreatedAt',taken)
    form.set('fileModifiedAt',taken)
    if (i===16) form.set('visibility','archive')
    ids.push((await api('assets',form)).id)
  }
  if (new Set(ids).size!==17) throw Error('Missing fixture')
  await api('albums',{albumName:'Summer walks',assetIds:ids.slice(0,8)})
  for (let attempt=0; attempt<100; attempt++) {
    const result = await fetch('http://127.0.0.1:2283/api/assets/'+ids[15]+'/thumbnail?size=preview',{headers})
    if (result.ok && (await result.arrayBuffer()).byteLength>0) {
      process.stdout.write(key.secret)
      return
    }
    await new Promise(resolve=>setTimeout(resolve,2000))
  }
  throw Error('Immich preview unavailable')
}
setup().catch(e=>{console.error(e.message);process.exitCode=1})
