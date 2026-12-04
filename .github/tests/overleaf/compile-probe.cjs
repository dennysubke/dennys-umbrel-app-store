/*
 * Run inside the disposable Overleaf web container, never a production one.
 * Exercises the real CLSI HTTP service, its resource download and LatexRunner.
 * API source: overleaf/overleaf@06a4989b4417f2fbc3d5d4d2e9fad7cea8863620
 * services/clsi/{app.js,app/js/RequestParser.js,test/acceptance/js/helpers/Client.js}
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const crypto = require('node:crypto');
const zlib = require('node:zlib');

const directory = '/var/lib/sharelatex/umbrel-review-fixture';
const mode = process.argv[2];
const stage = process.argv[3] || 'check';
assert.match(stage, /^[a-z0-9-]+$/);
const marker = 'UmbrelUpgradeFixture';
const projectId = 'umbrel-review-project';
const hash = data => crypto.createHash('sha256').update(data).digest('hex');

function crc32(data) {
  let crc = 0xffffffff;
  for (const byte of data) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function imageFixture() {
  function chunk(name, data) {
    const type = Buffer.from(name);
    const length = Buffer.alloc(4);
    length.writeUInt32BE(data.length);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(crc32(Buffer.concat([type, data])));
    return Buffer.concat([length, type, data, crc]);
  }
  const header = Buffer.alloc(13);
  header.writeUInt32BE(2, 0);
  header.writeUInt32BE(2, 4);
  header[8] = 8; header[9] = 2; // Two-by-two 8-bit RGB pixels.
  const pixels = Buffer.from([0, 255, 0, 0, 0, 255, 0, 0, 0, 0, 255, 255, 255, 0]);
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', header),
    chunk('IDAT', zlib.deflateSync(pixels)), chunk('IEND', Buffer.alloc(0))]);
}

async function request(path, {method = 'GET', body, timeout = 90000} = {}) {
  const response = await fetch(new URL(path, 'http://127.0.0.1:3013'), {
    method, redirect: 'manual', signal: AbortSignal.timeout(timeout),
    ...(body ? {headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {}),
  });
  return {status: response.status, body: Buffer.from(await response.arrayBuffer())};
}

async function waitReady() {
  for (let attempt = 0; attempt < 120; attempt++) {
    try {
      const clsi = await request('/status', {timeout: 3000});
      const web = await fetch('http://127.0.0.1/login', {redirect: 'manual', signal: AbortSignal.timeout(3000)});
      if (clsi.status === 200 && web.status >= 200 && web.status < 400) return;
    } catch (error) {}
    await new Promise(resolve => setTimeout(resolve, 2000));
  }
  throw new Error('Overleaf web and CLSI did not become ready.');
}

async function main() {
  if (mode === 'wait') { await waitReady(); return; }
  assert.ok(['seed', 'verify'].includes(mode), 'Expected seed, verify or wait.');
  if (mode === 'seed') {
    fs.mkdirSync(directory, {recursive: true});
    assert.ok(!fs.existsSync(`${directory}/fixture.json`), 'Refusing to overwrite an existing fixture.');
    const text = '\\documentclass{article}\n\\usepackage{graphicx}\n\\begin{document}\n' +
      marker + '\nGrüße aus Bremen.\n\\includegraphics[width=1cm]{fixture.png}\n\\end{document}\n';
    const png = imageFixture();
    fs.writeFileSync(`${directory}/main.tex`, text);
    fs.writeFileSync(`${directory}/fixture.png`, png);
    fs.writeFileSync(`${directory}/fixture.json`, JSON.stringify({projectId, marker, textSha256: hash(text), imageSha256: hash(png)}));
  }
  const expected = JSON.parse(fs.readFileSync(`${directory}/fixture.json`, 'utf8'));
  const text = fs.readFileSync(`${directory}/main.tex`);
  const png = fs.readFileSync(`${directory}/fixture.png`);
  assert.equal(hash(text), expected.textSha256, 'Project text changed across upgrade/restart.');
  assert.equal(hash(png), expected.imageSha256, 'Binary project file changed across upgrade/restart.');
  const fileserver = http.createServer((req, res) => {
    if (req.url !== '/fixture.png') { res.writeHead(404); res.end(); return; }
    res.writeHead(200, {'content-type': 'image/png', 'content-length': png.length});
    res.end(png);
  });
  await new Promise(resolve => fileserver.listen(0, '127.0.0.1', resolve));
  try {
    // Clear only generated output for this synthetic project, forcing a fresh
    // real compilation rather than accepting a PDF from the previous image.
    const cleared = await request(`/project/${projectId}`, {method: 'DELETE'});
    assert.equal(cleared.status, 204, 'Unable to clear the synthetic compile cache.');
    const compiled = await request(`/project/${projectId}/compile`, {method: 'POST', body: {compile: {
      options: {compiler: 'pdflatex', timeout: 60, stopOnFirstError: true, syncType: 'full', syncState: stage},
      rootResourcePath: 'main.tex',
      resources: [
        {path: 'main.tex', content: text.toString('utf8')},
        {path: 'fixture.png', url: `http://127.0.0.1:${fileserver.address().port}/fixture.png`, modified: '2026-12-04T00:00:00.000Z'},
      ],
    }}});
    assert.equal(compiled.status, 200, compiled.body.toString('utf8').slice(0, 4000));
    const result = JSON.parse(compiled.body.toString('utf8')).compile;
    assert.equal(result.status, 'success', JSON.stringify(result).slice(0, 4000));
    const pdf = result.outputFiles.find(file => file.path === 'output.pdf');
    assert.ok(pdf, 'CLSI did not return output.pdf.');
    const url = new URL(pdf.url);
    const downloaded = await request(url.pathname + url.search);
    assert.equal(downloaded.status, 200);
    assert.equal(downloaded.body.subarray(0, 5).toString('ascii'), '%PDF-');
    assert.ok(downloaded.body.length > 512);
    fs.writeFileSync(`${directory}/output-${stage}.pdf`, downloaded.body);
    console.log(JSON.stringify({stage, sourceHashesPreserved: true, clsiCompile: 'success', pdfBytes: downloaded.body.length}));
  } finally {
    await new Promise(resolve => fileserver.close(resolve));
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
