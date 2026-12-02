#!/usr/bin/env bash
set -euo pipefail
umask 077
umbrel() { docker exec opencloud-host umbreld client "$@"; }
result="$RUNNER_TEMP/opencloud-test"
mkdir -p "$result"

if [[ $1 == install ]]; then
  for attempt in $(seq 1 100); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name OpenCloud --password disposable-opencloud-host >/dev/null
  fixture="$RUNNER_TEMP/opencloud-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r denny-opencloud umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test OpenCloud package'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do
    [[ -s "$fixture/url" ]] && break
    sleep 1
  done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId denny-opencloud
else
  umbrel apps.stop.mutate --appId denny-opencloud
  umbrel apps.start.mutate --appId denny-opencloud
fi

umbrel apps.list.query | jq -e '.[] | select(.id == "denny-opencloud" and .port == 8845 and .requiresHttps) |
  select(.credentials.defaultUsername == "admin" and (.credentials.defaultPassword | length) > 0) |
  {path, credentials}' > "$result/app.json"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"

# Follow an ordinary LAN-IP bookmark through the real app proxy to the canonical hostname.
# Map that hostname to the disposable host without depending on runner mDNS.
for attempt in $(seq 1 90); do
  if effective=$(curl --silent --fail --location --max-redirs 3 --max-time 5 --noproxy '*' \
      --proto-redir '=https' --connect-to '::127.0.0.1:' --cacert "$result/ca.crt" \
      --output "$result/discovery.json" --write-out '%{url_effective}' \
      'http://127.0.0.1:8845/.well-known/openid-configuration') &&
      jq -e --arg effective "$effective" '(.issuer | test("^https://[a-zA-Z0-9.-]+\\.local:8845$")) and
      $effective == (.issuer + "/.well-known/openid-configuration")' "$result/discovery.json" >/dev/null; then
    # Verify the effective Docker bind, including umbrelOS path rewrites used during install.
    mount_source=$(docker exec opencloud-host docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/lib/opencloud"}}{{.Source}}{{end}}{{end}}' denny-opencloud_web_1)
    [[ "$mount_source" == */app-data/denny-opencloud/data/files ]] || { echo "Unexpected OpenCloud data mount: $mount_source" >&2; exit 1; }
    exit 0
  fi
  restarts=$(docker exec opencloud-host docker inspect --format '{{.RestartCount}}' denny-opencloud_web_1 2>/dev/null || true)
  if [[ ${restarts:-0} -gt 3 ]]; then
    echo 'OpenCloud restarted repeatedly before HTTPS discovery was available.' >&2
    exit 1
  fi
  sleep 2
done
echo 'HTTPS discovery did not return the canonical OpenCloud issuer through the Umbrel gateway.' >&2
exit 1
