'use strict'
const get = id => document.getElementById(id)
const small = matchMedia('(max-width: 700px)').matches
const touch = matchMedia('(pointer:coarse)').matches
const normalSize = small ? 11 : 16
const term = new Terminal({
  fontFamily: 'JetBrains, monospace', fontSize: normalSize, lineHeight: 1.15,
  scrollback: 0, allowProposedApi: false, allowTransparency: false, cursorBlink: false,
  theme: {
    background: '#0b1120', foreground: '#e6ecf9', cursor: '#7ef4ca',
    black: '#0b1120', brightBlack: '#8393af', white: '#edf2ff', brightWhite: '#ffffff',
    red: '#ff7584', brightRed: '#ff9a94', yellow: '#ffd36e', brightYellow: '#ffe7ad',
    green: '#57e6a8', brightGreen: '#9ef8b4', cyan: '#66ddf5', brightCyan: '#90f5ef',
    blue: '#8eb8ff', brightBlue: '#99adff', magenta: '#cca3ff', brightMagenta: '#ffa6e4'
  }
})
const fit = new FitAddon.FitAddon()
term.loadAddon(fit)
let socket, heartbeat
function send(packet) {
  if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(packet))
}
function dimensions() {return {cols:term.cols, rows:term.rows}}
function resize() {
  const size = fit.proposeDimensions()
  if (size) term.resize(Math.max(36,Math.min(400,size.cols)), Math.max(10,Math.min(140,size.rows)))
}
function font(delta) {
  term.options.fontSize = delta ? Math.max(9, Math.min(24, term.options.fontSize + delta)) : normalSize
  get('reset').textContent = term.options.fontSize
  resize()
  if (!touch) term.focus()
}
function disconnected(reason) {
  clearInterval(heartbeat)
  get('reason').textContent = reason
  get('offline').hidden = false
  get('state').className = ''
  get('state').textContent = 'Offline'
}
async function connect() {
  get('offline').hidden = true
  get('state').textContent = 'Connecting'
  term.reset()
  try {
    const response = await fetch('/session',{method:'POST',headers:{'X-Terminal':'open'},redirect:'error'})
    if (response.status === 429) return disconnected('Close another terminal and try again.')
    const ticket = await response.text()
    if (!response.ok || !/^[0-9a-f]{64}$/.test(ticket)) throw Error()
    const url = new URL('/terminal',location.href)
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    socket = new WebSocket(url)
    socket.binaryType = 'arraybuffer'
    socket.onopen = () => {
      send({ticket,...dimensions()})
      heartbeat = setInterval(()=>send({}),25000)
      if (!touch) term.focus()
    }
    socket.onmessage = ({data}) => {
      if (!get('state').className) {
        get('state').className = 'ready'
        get('state').textContent = 'Live'
      }
      term.write(new Uint8Array(data))
    }
    socket.onclose = () => disconnected('Terminal disconnected.')
  } catch {
    disconnected('Could not open a session. Check your Umbrel login and reload.')
  }
}
async function start() {
  await Promise.all([document.fonts.load('400 16px JetBrains'),document.fonts.load('700 16px JetBrains')])
  term.open(get('console'))
  term.onResize(()=>send(dimensions()))
  term.onData(data=>send({data}))
  font(0)
  new ResizeObserver(resize).observe(get('console'))
  get('minus').onclick = ()=>font(-1)
  get('plus').onclick = ()=>font(1)
  get('reset').onclick = ()=>font(0)
  get('resume').onclick = connect
  const help = document.querySelector('dialog')
  get('help').onclick = ()=>help.showModal()
  get('close').onclick = ()=>help.close()
  help.onclose = ()=>{if(!touch) term.focus()}
  const keys = {esc:'\x1b',enter:'\r',tab:'\t',up:'\x1b[A',down:'\x1b[B',space:' '}
  for (const button of document.querySelectorAll('nav button')) {
    button.onclick = () => {
      const key = button.dataset.key
      send({data:keys[key] || key})
      if (key === '/' || !touch) term.focus()
      else term.blur()
    }
  }
  window.addEventListener('pagehide',()=>socket?.close())
  await connect()
}
start().catch(()=>disconnected('Could not load the terminal. Reload this page.'))
