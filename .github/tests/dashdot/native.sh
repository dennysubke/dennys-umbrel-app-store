#!/usr/bin/env bash
# The nested OS has an overlay root. Check automatic drive matching against
# the actual mounted disks of the disposable Linux VM on each architecture.
set -Eeuo pipefail
export APP_DATA_DIR="$RUNNER_TEMP/native-dashdot"
cp -R denny-dashdot "$APP_DATA_DIR"
compose_file="$APP_DATA_DIR/docker-compose.yml"
# Provide the service image normally injected by Umbrel for Compose validation.
# Only the collector starts. There is no listener on the runner network.
printf 'services:\n  app_proxy:\n    image: scratch\n' >"$RUNNER_TEMP/proxy.yml"
compose() {
  docker compose -p dashdot-native -f "$compose_file" -f "$RUNNER_TEMP/proxy.yml" "$@"
}
trap 'compose down --volumes' EXIT
compose up -d --wait --wait-timeout 100 agent
if ! compose exec -T agent node - <<'JS'
const net = require('node:net')
const assert = require('node:assert/strict')
const timeout = setTimeout(() => { throw Error('Timed out waiting for storage') }, 75000)
const socket = net.connect('/run/dashdot/agent.sock')
socket.setEncoding('utf8')
let info, buffer = ''
socket.on('data', chunk => {
  const lines = (buffer + chunk).split('\n')
  buffer = lines.pop()
  for (const line of lines) {
    const msg = JSON.parse(line)
    if (msg.type === 'static') info = msg.info
    if (msg.type !== 'load' || msg.metric !== 'storage') continue
    const used = msg.data
    console.log('Native drive count', info.storage.length, 'with usage', used.filter(n => n >= 0).length)
    assert.equal(info.storage.length, used.length)
    assert(used.some((n, i) => n > 0 && n <= info.storage[i].size && !info.storage[i].virtual))
    clearTimeout(timeout)
    socket.destroy()
    return
  }
})
JS
then
  compose logs --no-color agent | sed -E 's/\x1B\[[0-9;]*m//g' | sed -n '/Storage ─/,/Agent ─/p' | head -40 || true
  exit 1
fi
