import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtemp, copyFile, readFile, rm, readdir} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {resolve} from 'node:path'
import {execFileSync} from 'node:child_process'
import {mkdirSync} from 'node:fs'

const tmp = await mkdtemp(resolve(tmpdir(), 'bitview-'))
const app = resolve('denny-bitview')
for (const name of ['runtime.mjs','server.mjs','start.html']) {
  const file = resolve(app,name + '.template')
  assert.doesNotMatch(await readFile(file,'utf8'), /\$[{A-Za-z_]/, 'Avoid unintended template expansion')
  await copyFile(file,resolve(tmp,name))
}
const {getBinary, progress, requirement, widget} = await import(resolve(tmp,'runtime.mjs'))
test.after(() => rm(tmp,{recursive:true,force:true}))

test('fresh and existing mainnet indexes, IBD, missing blocks and disk safety', () => {
  const info = {chain:'main', pruned:false, blocks:1025, headers:1025}
  const reason = (edits, space = 340, fresh = true) => requirement('mainnet',{...info,...edits},space,fresh)?.[0]
  assert.equal(reason({}),undefined)
  assert.equal(reason({pruned:true}),'Pruning')
  assert.equal(reason({chain:'regtest'}),'Network')
  assert.equal(reason({headers:1033}),'Syncing')
  assert.equal(reason({initialblockdownload:true}),'Syncing')
  assert.equal(reason({},260),'Storage')
  assert.equal(reason({},260,false),undefined)
  assert.equal(reason({},4,false),'Storage')
  assert.equal(requirement('regtest',{...info,chain:'regtest'},30,true),undefined)
})
test('mount only the selected network blocks, including external storage', () => {
  for (const [network,folder] of Object.entries({testnet:'testnet3',testnet4:'testnet4',signet:'signet',regtest:'regtest',mainnet:''})) {
    const base=resolve(tmp,'external volume')
    const expected=resolve(base,folder,'blocks')
    mkdirSync(expected,{recursive:true})
    const path=execFileSync('bash',['-ec','source "$1"; printf "%s" "$APP_DENNY_BITVIEW_BLOCKS"','bash',resolve(app,'exports.sh')],
      {env:{PATH:process.env.PATH,DEVICE_DOMAIN_NAME:'umbrel.local',APP_BITCOIN_DATA_DIR:base,APP_BITCOIN_NETWORK:network}}).toString()
    assert.equal(path,expected)
  }
})
test('progress only extracts heights and never exposes log text', () => {
  const state={phase:'Indexing'}
  progress(state,'Indexing block 12800... (private detail)')
  assert.deepEqual(state,{phase:'Indexing',height:12800})
  const result=widget({...state,mempool:0})
  assert.equal(result.items.length,4)
  assert.equal(result.items[1].text,'12800')
  assert.equal(result.items[2].text,'0')
  assert.doesNotMatch(JSON.stringify(result),/private/)
})
test('both builds reject a substituted binary before decompression', async t => {
  const cache=resolve(tmp,'cache')
  const downloads = []
  t.mock.method(globalThis,'fetch',async url => {
    downloads.push(url)
    return new Response('invalid')
  })
  for (const arch of ['x64','arm64']) {
    await assert.rejects(getBinary(cache,tmp,arch),/checksum/)
    assert.deepEqual(await readdir(cache),[])
  }
  await assert.rejects(getBinary(cache,tmp,'ia32'),/Unsupported CPU/)
  assert.equal(downloads.length, 2)
  for (const [i, arch] of ['amd64','arm64'].entries()) {
    const url = new URL(downloads[i])
    assert.equal(url.origin, 'https://github.com')
    assert.ok(url.pathname.startsWith('/dennysubke/bitview-umbrel/releases/download/'))
    assert.ok(url.pathname.endsWith('/bitviewd-linux-' + arch + '.gz'))
  }
})
