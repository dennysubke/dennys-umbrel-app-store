#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "SimpleX Chat check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-simplex-chat
container=${app}_chat_1
fixture="$RUNNER_TEMP/simplex-chat"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec simplex-chat-host "$@"; }
umbrel() { host umbreld client "$@"; }
chat() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install SimpleX Chat'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-simplex-chat-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8964' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n simplex-chat-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..120}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
        chat test -s /config/.local/share/simplex/simplex_v1_chat.db &&
        chat test -s /config/.local/share/simplex/simplex_v1_agent.db; then return; fi
    sleep 2
  done
  return 1
}
ready

host docker inspect "$container" | jq -e --arg origin "SELKIES_ALLOWED_ORIGINS=https://$domain:8964" '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-simplex-chat_desktop"]) and
  (.Config.Env | index($origin) != null) and
  (.Mounts | any(.Destination == "/runtime" and (.RW | not)))' >/dev/null
chat pgrep -u 1000 -x simplex
chat grep -q '^java-options=-Djpackage.app-version=7.1.7$' /runtime/client/lib/app/simplex.cfg
[[ $(chat uname -m) == "$(uname -m)" ]]
[[ $(curl --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 10 -sS -o /dev/null -w '%{http_code}' "https://$domain:8964/") == 302 ]]
python3 .github/tests/simplex-chat/browser.py "$domain" install

host docker exec --user 1000:1000 "$container" sh -ec '
  test ! -w /runtime/client/bin/simplex
  echo "attachment" > /config/Downloads/example.txt
  echo "profile" > /config/.config/simplex/persistence-test
'
[[ $(host cat "/home/umbrel/umbrel/home/Downloads/SimpleX Chat/example.txt") == attachment ]]
identity=$(chat stat -c '%i' /config/.local/share/simplex/simplex_v1_chat.db)
client=$(chat stat -c '%i' /runtime/client/bin/simplex)

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(chat cat /config/.config/simplex/persistence-test) == profile ]]
[[ $(chat cat /config/Downloads/example.txt) == attachment ]]
[[ $(chat stat -c '%i' /config/.local/share/simplex/simplex_v1_chat.db) == "$identity" ]]
[[ $(chat stat -c '%i' /runtime/client/bin/simplex) == "$client" ]]
python3 .github/tests/simplex-chat/browser.py "$domain" restart
echo "Verified SimpleX Chat on $(uname -m)"
