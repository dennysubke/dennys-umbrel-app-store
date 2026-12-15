// Fixed local REST responses for a disposable installation without a synced chain.
const {createHash} = require('node:crypto')
const {createServer} = require('node:http')
const recent = Array.from({length: 120}, (_, i) => {
  const txid = createHash('sha256').update('matrix-example-' + i).digest('hex')
  const vsize = 141 + i * 7
  const rate = [14, 3, 5, 6, 9, 4, 16, 8, 2, 1, 5, 12, 4, 23, 3, 2, 7, 5, 8][i % 19]
  return {txid, fee: vsize * rate, vsize, value: 1230000 + 5003 * i}
})
const tx = {txid: recent[0].txid, version: 2, size: 222, weight: 561, fee: recent[0].fee, locktime: 0,
  vin: [{txid: recent[1].txid, vout: 0, sequence: 4294967293, prevout: {value: 1231974, scriptpubkey_type: 'v0_p2wpkh'}}],
  vout: [{value: 800000, scriptpubkey_type: 'v0_p2wpkh'}, {value: 430000, scriptpubkey_type: 'v0_p2wpkh'}],
  status: {confirmed: false}}
const routes = {
  '/api/mempool/recent': recent,
  '/api/v1/fees/recommended': {fastestFee: 14, halfHourFee: 9, hourFee: 5, economyFee: 3, minimumFee: 1},
  '/api/v1/blocks': [{height: 965412, size: 1560000, tx_count: 3620, timestamp: Math.floor(Date.now()/1000)-180}],
  ['/api/tx/' + tx.txid]: tx,
  ['/api/tx/' + tx.txid + '/outspends']: [{spent: false}, {spent: false}]
}
const start = Date.now()
createServer((req, res) => {
  const result = req.url === '/api/mempool'
    ? {count: 28772 + Math.floor((Date.now() - start) / 250), vsize: 18520000, total_fee: 83240000}
    : routes[req.url]
  res.writeHead(result ? 200 : 404, {'Content-Type': 'application/json'})
  res.end(JSON.stringify(result || {}))
}).listen(3080, '127.0.0.1')
