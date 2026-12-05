#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-bookorbit
fixture="$RUNNER_TEMP/bookorbit-store"
repo="$fixture/repositories/umbrel-apps.git"
host() { docker exec orbit-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Reader --password disposable-umbrel-reader >/dev/null
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install BookOrbit'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -er 'select(.port == 6061 and .requiresHttps) | .credentials.password | select(length >= 16)' > "$fixture/setup-token"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
export SSL_CERT_FILE="$fixture/ca.crt" BOOKORBIT_ORIGIN="https://$domain:6061" BOOKORBIT_FIXTURE="$fixture"
export BOOKORBIT_PDF=.github/tests/moinpdf/growth030/invoice.pdf
media=/home/umbrel/umbrel/home/Downloads/BookOrbit
host test -d "$media/Inbox"
docker exec -i --user 1000:1000 orbit-host sh -c 'cat > "$1"' sh "$media/Books/orbit.pdf" < "$BOOKORBIT_PDF"

wait_ready() {
  curl -fsS --retry 65 --retry-all-errors --retry-delay 2 --max-time 4 "$BOOKORBIT_ORIGIN/api/v1/health" -o /dev/null
}
wait_ready
python3 .github/tests/bookorbit/read.py setup
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/bookorbit/read.py reopen
host docker exec "${app}_db_1" psql -U bookorbit -tAc "SELECT extname FROM pg_extension WHERE extname='vector'" | grep -Fx vector
host docker inspect "${app}_db_1" | jq -e '.[0] | (.HostConfig.PortBindings // {} | length == 0) and (.NetworkSettings.Networks | keys == ["denny-bookorbit_library"])' >/dev/null
