// Runs in the disposable official Immich server. Create tiny, distinct PNG fixtures.
const {randomBytes} = require('node:crypto')
const {crc32, deflateSync} = require('node:zlib')
const uint = (value) => {const bytes = Buffer.alloc(4); bytes.writeUInt32BE(value); return bytes}
function chunk(type, data) {
  const block = Buffer.concat([Buffer.from(type), data])
  return Buffer.concat([uint(data.length), block, uint(crc32(block))])
}
function photo(i) {
  const w=780,h=610, rows=[]
  const header = Buffer.concat([uint(w), uint(h), Buffer.from([8,2,0,0,0])])
  for(let y=0;y<h;y++) {
    const row=Buffer.alloc(1+w*3)
    for(let x=0;x<w;x++) {
      const a=i*0.49, u=x/w, v=y/h, sun=0.28+0.042*i
      let c=[75+170*v,79+115*v,157+55*v]
      if(Math.hypot(x-sun*w,y-210)<77)c=[255,228,151]
      if(v>0.52+0.08*Math.sin(u*8+a)+0.03*Math.sin(u*23)) c=[156,82,133]
      if(v>0.64+0.12*Math.sin(u*6-a)+0.03*Math.cos(u*20))c=[78,60,117]
      if(v>0.71)c=[43+65*(1-v),95+30*Math.sin(v*210),143]
      if(v>0.71 && Math.abs(u-sun+0.02*Math.sin(y*0.6))<0.08 && Math.sin(y*1.6)>0.1)c=[255,171,120]
      if(v>0.79+0.17*Math.sin(u*4+a))c=[27,32,63]
      for(let j=0;j<3;j++)row[x*3+1+j]=Math.floor(c[j])
    }
    rows.push(row)
  }
  return new Blob([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',header),chunk('IDAT',deflateSync(Buffer.concat(rows))),chunk('IEND',Buffer.alloc(0))],{type:'image/png'})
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
  const key = await api('api-keys',{name:'Swipe',permissions:['asset.view','asset.read','asset.update','album.read','albumAsset.create','user.read']})
  const ids = []
  for (let i=0; i<17; i++) {
    const form = new FormData()
    const taken = new Date(Date.UTC(2008+i,5,10)).toISOString()
    form.set('assetData',photo(i),'Lake-'+i+'.png')
    form.set('fileCreatedAt',taken)
    form.set('fileModifiedAt',taken)
    if (i===16) form.set('visibility','archive')
    ids.push((await api('assets',form)).id)
  }
  if (new Set(ids).size!==17) throw Error('Missing fixture')
  await api('albums',{albumName:'Summer walks',assetIds:ids.slice(0,8)})
  await api('albums',{albumName:'Lake postcards',assetIds:ids.slice(8,12)})
  await api('albums',{albumName:'Print shortlist',assetIds:ids.slice(12,15)})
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
