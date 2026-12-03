#!/usr/bin/env bash
set -euo pipefail

app=denny-mailcow
umbrel() { docker exec mailcow-host umbreld client "$@"; }
engine() { docker exec mailcow-host docker "$@"; }

if [[ "$1" == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Mailcow --password disposable-mailcow-host >/dev/null
  fixture="$RUNNER_TEMP/mailcow-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r "$app" umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install mailcow'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do [[ ! -s "$fixture/url" ]] || break; sleep 1; done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId "$app"
else
  umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"MAILCOW_HOSTNAME","value":"mail.example.org"}]' >/dev/null
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

login_page="$RUNNER_TEMP/mailcow-login.html"
for attempt in $(seq 1 120); do
  status=$(curl -ksSL --noproxy '*' --resolve umbrel.local:12480:127.0.0.1 \
    --max-time 8 -o "$login_page" -w '%{http_code}' https://umbrel.local:12480/admin/ || true)
  if [[ "$status" == 200 ]] && grep -q 'name="login_user"' "$login_page"; then break; fi
  if (( attempt % 10 == 0 )); then echo "Waiting for the admin form (HTTP $status)"; fi
  [[ $attempt -lt 120 ]] || { echo 'The admin login did not become ready'; exit 1; }
  sleep 3
done
for attempt in $(seq 1 70); do
  # PHP can accept a login before the independent SOGo workers are ready.
  status=$(curl -ksS --noproxy '*' --resolve umbrel.local:12480:127.0.0.1 \
    --max-time 8 -o /dev/null -w '%{http_code}' https://umbrel.local:12480/SOGo/so/ || true)
  case "$status" in 200|301|302|303) break ;; esac
  [[ $attempt -lt 70 ]] || { echo "SOGo did not become ready (HTTP $status)"; exit 1; }
  sleep 3
done
umbrel apps.list.query | jq -e 'any(.[]; .id == "denny-mailcow" and .port == 12480 and .requiresHttps)' >/dev/null
if [[ "$1" == restart ]]; then
  for service in php-fpm sogo dovecot postfix nginx acme watchdog; do
    [[ "$(engine exec "denny-mailcow_${service}-mailcow_1" printenv MAILCOW_HOSTNAME)" == mail.example.org ]]
  done
fi
# Check the public HTTP-01 route independently of the Umbrel HTTPS gateway.
engine exec denny-mailcow_acme-mailcow_1 sh -c 'echo mailcow-challenge > /var/www/acme/umbrel-ci'
[[ "$(curl -fsS http://127.0.0.1:12481/.well-known/acme-challenge/umbrel-ci)" == mailcow-challenge ]]
[[ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:12481/admin)" == 308 ]]
