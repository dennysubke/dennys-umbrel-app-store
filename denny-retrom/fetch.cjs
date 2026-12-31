const fs = require('node:fs');
const {pipeline}=require('node:stream/promises');
const {createHash}=require('node:crypto');
(async()=>{
 if(fs.existsSync('public/emulator-js/package.json') && JSON.parse(fs.readFileSync('public/emulator-js/package.json')).version==='4.2.3') return;
 const redir=await fetch('https://github.com/EmulatorJS/EmulatorJS/releases/download/v4.2.3/4.2.3.7z',{redirect:'manual'});
 const link=new URL(redir.headers.get('location'));
 if(link.origin!=='https://release-assets.githubusercontent.com') throw Error('origin');
 const r=await fetch(link,{redirect:'error'});
 if(!r.ok||Number(r.headers.get('content-length'))!==303554683) throw Error('size');
 const hash=createHash('sha256');
 fs.rmSync('release.part',{force:true});
 await pipeline(r.body,async function*(source){for await(const chunk of source){hash.update(chunk);yield chunk}},fs.createWriteStream('release.part',{flags:'wx'}));
 if(hash.digest('hex')!=='07d451bc06fa3ad04ab30d9b94eb63ac34ad0babee52d60357b002bde8f3850b') throw Error('digest');
 fs.renameSync('release.part','release.7z');
})().catch(()=>{console.error('EmulatorJS verification failed');process.exit(1)});
