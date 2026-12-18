#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Ferret check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-ferret
container=${app}_web_1
fixture="$RUNNER_TEMP/ferret"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ferret-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec ferret-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18498([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ferret/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Ferret'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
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
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18498' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:18498"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() { curl --noproxy '*' -sS --max-time 15 "$@"; }
ready() {
  for attempt in {1..100}; do
    if request -f "$origin/healthz" 2>/dev/null | jq -e '.ok and .app == "ferret"' >/dev/null; then return; fi
    sleep 2
  done
  echo 'Ferret did not become ready through the Umbrel HTTPS gateway' >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
test "$(web printenv PUBLIC_URL)" = "$origin"
test "$(web printenv ALLOW_SIGNUP)" = false
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-ferret_ferret"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] | sort == ["/backups","/data"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
test "$(web stat -c %a /data/secrets.json)" = 600
secrets=$(web sha256sum /data/secrets.json)
test "$(request -w '%{http_code}' -o /dev/null "$origin/")" = 302
test "$(request -w '%{http_code}' -o /dev/null "$origin/api/auth/get-session")" = 302
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
request -f -b "$fixture/cookies" "$origin/" -o "$fixture/index"
grep -qi '<title>Ferret' "$fixture/index"
bash .github/tests/ferret/household.sh "$fixture" "$origin" setup
umbrel apps.setSettings.mutate --appId "$app" --environment \
  '[{"name":"VAPID_SUBJECT","value":"mailto:admin@example.org"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test "$(web printenv VAPID_SUBJECT)" = mailto:admin@example.org
test "$(web sha256sum /data/secrets.json)" = "$secrets"
bash .github/tests/ferret/household.sh "$fixture" "$origin" restart
echo "Verified Ferret on $arch, including admin setup, attachments, settings, backups, API and MCP"
