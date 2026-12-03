#!/usr/bin/env bash
set -euo pipefail

app=denny-mirotalk-p2p
state="$RUNNER_TEMP/mirotalk-p2p"
umask 077
mkdir -p "$state"
host() { docker exec mirotalk-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in {1..90}; do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name MiroTalk --password disposable-mirotalk-ci >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install MiroTalk P2P'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId "$app"
  umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 4589 and .requiresHttps) | .credentials | select(.defaultUsername == "host" and (.defaultPassword | length) == 64)' > "$state/credentials.json"
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:4589\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
elif [[ $1 == restart ]]; then
  umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"STUN_SERVER_ENABLED","value":"false"}]' >/dev/null
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
  test "$(host docker exec denny-mirotalk-p2p_web_1 printenv STUN_SERVER_ENABLED)" = false
else
  exit 2
fi

origin=$(cat "$state/origin")
for attempt in {1..90}; do
  if curl --noproxy '*' -fsSL --max-time 8 --cacert "$state/ca.crt" "$origin/" -o "$state/login.html" 2>/dev/null && grep -Fq 'id="loginButton"' "$state/login.html"; then break; fi
  sleep 2
done
grep -Fq 'id="loginButton"' "$state/login.html"
test "$(host docker exec denny-mirotalk-p2p_web_1 node -p 'require("./package.json").version')" = 2.3.95
curl --noproxy '*' -fsS --cacert "$state/ca.crt" "$origin/stats" | jq -e '.enabled == false' >/dev/null
# The leaf key is used only for the test browser's local Umbrel certificate.
domain=${origin#https://}
domain=${domain%:*}
openssl s_client -connect "$domain:4589" -servername "$domain" </dev/null 2>/dev/null | openssl x509 -pubkey -noout | openssl pkey -pubin -outform DER | openssl dgst -sha256 -binary | openssl base64 -A > "$state/spki"
