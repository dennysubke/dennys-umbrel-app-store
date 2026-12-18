#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Orca check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-orca
container=${app}_web_1
fixture="$RUNNER_TEMP/orca"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec orca-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec orca-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])13035([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-orca/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Orca'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13035 and (.credentials.password | length >= 20)' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n orca-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..300}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if (( attempt % 15 == 0 )); then
      host docker logs --tail 3 denny-orca_install_1
      host docker logs --tail 4 "$container"
    fi
    if [[ $(host docker inspect "$container" -f '{{.RestartCount}}') -ge 3 ]]; then return 1; fi
    sleep 3
  done
  return 1
}
for phase in install restart; do
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  host docker inspect "$container" | jq -e '.[0] |
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    .HostConfig.CapDrop == ["ALL"] and (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-orca_orca"]) and
    any(.Mounts[]; .Destination == "/tools" and (.RW | not)) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  web sh -ec '
    test "$(id -u)" = 1000
    git --version
    cd /tools/release-*
    grep -Fx "orca 1.4.314" orca/VERSION
    test -s orca/out/renderer/.orca-web-client-files.json
    ./orca/bin/orca-ide status --json >/dev/null
    ./codex/bin/codex --version | grep -F 0.178.0
    ./claude/claude --version | grep -F 2.1.352
    ./gh/bin/gh --version | grep -F 2.108.0
    test -d "$CODEX_HOME"
    test -s "$ORCA_USER_DATA_PATH/orca-runtime.json"
  '
  if [[ $phase == install ]]; then
    web sh -ec '
      git init -q -b main /workspace/tidal-station
      cd /workspace/tidal-station
      echo "# Tidal station" > README.md
      git add README.md
      git -c user.name=Tester -c user.email=test@example.invalid commit -qm "First reading"
      /tools/release-*/orca/bin/orca-ide repo add --path /workspace/tidal-station --json >/dev/null
    '
  fi
  web sh -ec '/tools/release-*/orca/bin/orca-ide repo list --json | grep -q tidal-station'
  printf '%s' "$password" | python3 -u .github/tests/orca/browser.py "$domain" "$phase" "$fixture"
  web sh -ec '/tools/release-*/orca/bin/orca-ide pair devices --json' | jq -e 'any(.result.devices[]; .scope=="runtime" and .pairedAt!=null)' >/dev/null
  # Run by name inside a real Orca PTY, where a login shell can reset PATH.
  marker="/workspace/terminal-$phase"
  command='test -z "$PAIR_PASSWORD" && git --version && codex --version && claude --version && gh --version && command -v orca-ide'
  web sh -ec '/tools/release-*/orca/bin/orca-ide terminal create --worktree path:/workspace/tidal-station --command "$1" --json >/dev/null' sh \
    "{ $command; } >$marker.log 2>&1 && touch $marker"
  for attempt in {1..45}; do
    if web test -f "$marker"; then break; fi
    sleep 1
  done
  web cat "$marker.log"
  web test -f "$marker"
  echo "Git, Codex, Claude Code, GitHub CLI and Orca CLI available in an Orca terminal after $phase"
  if [[ $phase == install ]]; then
    web sh -ec 'echo saved > /workspace/check; echo settings > "$CODEX_HOME/check"'
    umbrel files.createDirectory.mutate --path "/Home/Projects" >/dev/null
    umbrel apps.setSettings.mutate --appId "$app" \
      --folderAccess '[{"id":"existing-projects","sourcePath":"/Home/Projects"}]' \
      --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    web sh -ec 'test "$(cat /workspace/check)" = saved; test "$(cat "$CODEX_HOME/check")" = settings; test "$TZ" = Europe/Berlin; touch /projects/check'
  fi
done
echo "Verified Orca on $(uname -m)"
