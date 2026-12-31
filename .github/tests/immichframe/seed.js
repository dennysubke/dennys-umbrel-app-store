const photo=require('fs').readFileSync(0);
(async()=>{
 let token;
 async function post(path,data){
  const headers=token?{authorization:'Bearer '+token}:{};
  if(!(data instanceof FormData)){headers['content-type']='application/json';data=JSON.stringify(data)}
  const r=await fetch('http://127.0.0.1:2283/api/'+path,{method:'POST',headers,body:data});
  if(!r.ok)throw Error(path+' '+r.status);
  return r.json();
 }
 const email='studio@example.org',password=require('crypto').randomBytes(24).toString('hex');
 await post('auth/admin-sign-up',{name:'Studio',email,password});
 token=(await post('auth/login',{email,password})).accessToken;
 if(!token)throw Error('login');
 const form=new FormData();
 form.append('assetData',new Blob([photo],{type:'image/png'}),'Coast.png');
 for(const field of ['fileCreatedAt','fileModifiedAt'])form.append(field,'2025-07-14T16:30:00Z');
 const asset=await post('assets',form);
 const key=await post('api-keys',{name:'Frame',permissions:'album.read album.statistics asset.view asset.read asset.statistics face.read memory.read person.read person.statistics tag.read'.split(' ')});
 if(!asset.id||!key.secret)throw Error('fixture');
 console.log(JSON.stringify([asset.id,key.secret]));
})().catch(err=>{console.error(/^[-a-z/]+ [0-9]{3}$/.test(err.message)?err.message:'fixture error');process.exit(1)})
