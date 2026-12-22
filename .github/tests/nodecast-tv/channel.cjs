// Run only in the disposable test container, without a published port.
const {execFileSync} = require('node:child_process')
const http = require('node:http')
const sample = execFileSync('ffmpeg', [
  '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=128x72:rate=10',
  '-f', 'lavfi', '-i', 'sine=sample_rate=48000', '-t', '12', '-c:v', 'libx264', '-threads', '1',
  '-preset', 'ultrafast', '-g', '20', '-c:a', 'aac', '-f', 'mpegts', 'pipe:1'
], {timeout: 20000, maxBuffer: 4000000})
const stamp = offset => new Date(Date.now() + offset).toISOString().replace(/[-T:]/g, '').slice(0, 14) + ' +0000'
const playlist = '#EXTM3U\n#EXTINF:-1 tvg-id="demo" group-title="Studio",Studio One\nhttp://web:18989/sample.ts\n'
const guide = '<tv><channel id="demo"><display-name>Studio One</display-name></channel>' +
  '<programme channel="demo" start="' + stamp(-1800000) + '" stop="' + stamp(1800000) +
  '"><title>Morning Report</title></programme></tv>'
http.createServer((request, response) => {
  const item = new Map([
    ['/guide.xml', ['application/xml', guide]],
    ['/tv.m3u', ['audio/x-mpegurl', playlist]],
    ['/sample.ts', ['video/mp2t', sample]]
  ]).get(request.url)
  if (!item) return response.writeHead(404).end()
  const [type, body] = item
  response.writeHead(200, {'Content-Type': type, 'Content-Length': Buffer.byteLength(body)})
  response.end(body)
}).listen(18989)
