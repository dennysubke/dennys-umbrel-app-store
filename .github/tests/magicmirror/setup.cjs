const fs = require('node:fs');
const file = '/settings/modules.json';
const initial = [
  {module:'clock',position:'top_center',config:{displayType:'both',analogSize:'240px',showWeek:true}},
  {module:'compliments',position:'lower_third',config:{compliments:{anytime:['Make a little time for yourself.'],morning:[],afternoon:[],evening:[]}}}
];
try { fs.writeFileSync(file, JSON.stringify(initial,null,2)+'\n',{flag:'wx',mode:0o600}); }
catch(e) { if(e.code !== 'EEXIST') throw e; }
const modules = JSON.parse(fs.readFileSync(file,'utf8'));
if(!Array.isArray(modules) || !modules.length || modules.some(m=>!['clock','compliments','helloworld','calendar','newsfeed','weather','alert'].includes(m.module))) throw Error('Expected stock display modules');
const config = {address:'0.0.0.0',port:8080,language:'en',timeFormat:24,units:'metric',
  ipWhitelist:['127.0.0.1','::1','::ffff:127.0.0.1','172.16.0.0/12','10.0.0.0/8','192.168.0.0/16'],
  allowedOrigins:[new URL(process.env.MIRROR_ORIGIN).origin],modules};
fs.writeFileSync('/opt/magic_mirror/runtime/config.js','module.exports = '+JSON.stringify(config).replaceAll('$','\\u0024')+';\n',{mode:0o600});
