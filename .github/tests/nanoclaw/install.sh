#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-nanoclaw
fixture="$RUNNER_TEMP/nanoclaw"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec nanoclaw-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name NanoClaw --password disposable-umbrel-fixture >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test NanoClaw installation'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
python3 -m venv "$fixture/venv"
"$fixture/venv/bin/pip" -q install websockets==15.0.1
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 4191 and .credentials.username == "nanoclaw"' "$fixture/details.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
pass=$(jq -er '.credentials.password | select(length >= 16)' "$fixture/details.json")
origin="https://$domain:4191"
request() { curl --noproxy '*' -sS --max-time 12 --cacert "$fixture/ca.crt" --resolve "$domain:4191:127.0.0.1" "$@"; }
ready() {
  local deadline=$((SECONDS + 1800))
  while (( SECONDS < deadline )); do
    if [[ $(request -o /dev/null -w '%{http_code}' "$origin/" 2>/dev/null || true) == 401 ]] &&
       [[ $(request -u "nanoclaw:$pass" -o /dev/null -w '%{http_code}' "$origin/console/token" 2>/dev/null || true) == 200 ]] &&
       [[ $(request -u "nanoclaw:$pass" -o /dev/null -w '%{http_code}' "$origin/dashboard/" 2>/dev/null || true) == 200 ]]; then
      return 0
    fi
    sleep 5
  done
  for path in / /console/token /dashboard/; do
    request -u "nanoclaw:$pass" -o /dev/null -w "$path HTTP %{http_code}\\n" "$origin$path" || true
  done
  return 1
}
echo 'Waiting for the password-protected landing page, dashboard and console'
ready
host docker inspect "${app}_vm_1" | jq -e '.[0] | .HostConfig.Privileged == false and .HostConfig.ReadonlyRootfs and (.HostConfig.CapDrop | index("ALL") != null) and (.HostConfig.PortBindings // {} | length == 0) and ([.Mounts[] | select(.Type == "bind") | .Destination] == ["/state"]) and (.Config.User == "1000:1000")'
for path in / /dashboard/ /api/clis /console/ /console/token; do
  [[ $(request -u nanoclaw:wrong -o /dev/null -w '%{http_code}' "$origin$path") == 401 ]]
done
echo 'Opening the landing page'
request --fail -u "nanoclaw:$pass" "$origin/" | grep -q 'Your agent workspace'
echo 'Opening the upstream dashboard'
request --fail -u "nanoclaw:$pass" "$origin/dashboard/" | grep -q '<title>clidash</title>'
echo 'Opening the browser console'
request --fail -u "nanoclaw:$pass" "$origin/console/" -o "$fixture/terminal.html"
grep -qi 'ttyd' "$fixture/terminal.html"
"$fixture/venv/bin/python" .github/tests/nanoclaw/console.py "$fixture" "$domain" first
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
"$fixture/venv/bin/python" .github/tests/nanoclaw/console.py "$fixture" "$domain" restart
