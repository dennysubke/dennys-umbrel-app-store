const http = require('node:http');
const fs = require('node:fs');
const stages = {
  download: 'Downloading and verifying the source and exercise catalog.',
  packages: 'Installing the required packages.',
  build: 'Building the workout planner on your Umbrel.',
  ready: 'Preparing your local training log.',
  failed: 'Setup was interrupted. Check your internet connection, available disk space and the app logs. Umbrel will retry automatically.',
};
http.createServer((req, res) => {
  let stage;
  try { stage = fs.readFileSync('/runtime/status', 'utf8').trim(); } catch {}
  res.writeHead(200, {'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});
  res.end(`<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1">
  <meta http-equiv="refresh" content="10;url=/"><title>Workout.cool</title>
  <style>body{display:grid;place-items:center;min-height:100dvh;background:#222e36;color:white;margin:0;font:18px/1.5 system-ui}
  main{max-width:28rem;padding:2rem}h1,progress{color:#f7d96c;accent-color:#f7d96c}small{color:#b9c9d4}</style>
  <main><h1>Workout.cool</h1><progress></progress><p>${stages[stage] || 'Starting setup…'}</p>
  <small>First launch can take several minutes. This page refreshes automatically.</small></main></html>`);
}).listen(3000, '0.0.0.0');
