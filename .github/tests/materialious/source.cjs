// A small Invidious-compatible test source, only on the disposable
// container's loopback interface. The player and both proxies are real.
const { readFileSync } = require('node:fs')
const { createServer } = require('node:http')
const origin = 'http://127.0.0.1:19038'
const clip = {
  type: 'video', videoId: 'matTest001A', title: 'Materialious playback test',
  author: 'Video test', authorId: 'UC0123456789012345678901',
  authorUrl: '/channel/UC0123456789012345678901', authorThumbnails: [],
  videoThumbnails: [{ url: origin + '/poster.jpg', width: 320, height: 180 }],
  authorVerified: false, subCountText: '1', lengthSeconds: 14,
  description: 'DASH test', descriptionHtml: 'DASH test', published: 1738633600,
  publishedText: 'recently', keywords: [], isListed: true, liveNow: false,
  premium: false, isUpcoming: false, likeCount: 0, dislikeCount: 0,
  viewCount: 1, viewCountText: '1', allowRatings: true,
  adaptiveFormats: [], formatStreams: [], captions: [], recommendedVideos: [],
  storyboards: [], dashUrl: origin + '/test.mpd'
}
const manifest = readFileSync('test.mpd', 'utf8')
  .replace('<Period ', '<BaseURL>' + origin + '/</BaseURL><Period ')

createServer((req, res) => {
  const file = new URL(req.url, origin).pathname.slice(1)
  function send(type, data) {
    res.writeHead(200, { 'Content-Type': type, 'Content-Length': Buffer.byteLength(data) })
    res.end(data)
  }
  if (file === 'api/v1/videos/' + clip.videoId) return send('application/json', JSON.stringify(clip))
  if (file === 'api/v1/comments/' + clip.videoId) return send('application/json', '{"comments":[],"commentCount":0}')
  if (file === 'test.mpd') return send('application/dash+xml', manifest)
  if (file === 'poster.jpg') return send('image/jpeg', readFileSync(file))
  if (/^(init-stream0|chunk-stream0-0000[1-7])\.webm$/.test(file)) {
    return send('video/webm', readFileSync(file))
  }
  res.writeHead(404).end()
}).listen(19038, '127.0.0.1')
