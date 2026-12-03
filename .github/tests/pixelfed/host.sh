#!/usr/bin/env bash
set -euo pipefail

app=denny-pixelfed
state="$RUNNER_TEMP/pixelfed-test"
umask 077
mkdir -p "$state/screens"
umbrel() { docker exec pixelfed-host umbreld client "$@"; }
inner() { docker exec pixelfed-host docker "$@"; }
case "$1" in
  install)
    for attempt in $(seq 1 90); do
      if umbrel user.exists.query >/dev/null 2>&1; then break; fi
      sleep 3
    done
    umbrel user.register.mutate --name Pixelfed --password disposable-pixelfed-host >/dev/null
    fixture="$RUNNER_TEMP/pixelfed-store"
    repo="$fixture/repositories/umbrel-apps.git"
    mkdir -p "$repo"
    cp -r "$app" umbrel-app-store.yml "$repo/"
    git -C "$repo" init -q --initial-branch=main
    git -C "$repo" add .
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Pixelfed'
    npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
    node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
    pid=$!
    trap 'kill "$pid" 2>/dev/null || true' EXIT
    for attempt in $(seq 1 30); do [[ -s "$fixture/url" ]] && break; sleep 1; done
    umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
    umbrel apps.install.mutate --appId "$app"
    umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 4588 and .requiresHttps)' > "$state/app.json"
    host=$(inner exec denny-pixelfed_web_1 printenv PIXELFED_LAN_HOST)
    [[ $host =~ ^[A-Za-z0-9.-]+\.local$ ]]
    printf '127.0.0.1 %s\n' "$host" | sudo tee -a /etc/hosts >/dev/null
    echo "https://$host:4588" > "$state/origin"
    umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
    ;;
  restart)
    inner exec denny-pixelfed_web_1 sha256sum storage/oauth-public.key > "$state/oauth-key"
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    inner exec denny-pixelfed_web_1 sha256sum storage/oauth-public.key | diff "$state/oauth-key" -
    ;;
  public)
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"PIXELFED_PUBLIC_DOMAIN","value":"photos.example.org"}]' >/dev/null
    # Send the request to the Umbrel gateway exactly as a TLS-terminating proxy does.
    origin=$(cat "$state/origin")
    for attempt in $(seq 1 50); do
      location=$(curl --noproxy '*' --cacert "$state/ca.crt" --max-time 8 -sS -o /dev/null -w '%{redirect_url}' "$origin/login" || true)
      if [[ $location == https://photos.example.org/login ]] &&
        curl --noproxy '*' -fsS --max-time 8 -H 'Host: photos.example.org' -H 'X-Forwarded-Proto: https' \
          'http://127.0.0.1:4588/.well-known/webfinger?resource=acct:photoadmin@photos.example.org' 2>/dev/null | \
          jq -e '.subject == "acct:photoadmin@photos.example.org" and any(.links[]; .rel == "self" and (.href | startswith("https://photos.example.org/")))'; then
        exit 0
      fi
      sleep 3
    done
    exit 1
    ;;
esac
origin=$(cat "$state/origin")
for attempt in $(seq 1 90); do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 8 "$origin/login" 2>/dev/null | grep 'name="password"' >/dev/null &&
    inner exec denny-pixelfed_worker_1 php artisan horizon:status >/dev/null 2>&1; then exit 0; fi
  sleep 3
done
echo 'Pixelfed did not become ready through the Umbrel HTTPS gateway.' >&2
exit 1
