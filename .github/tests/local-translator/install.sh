#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "local-translator check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-local-translator
fixture="$RUNNER_TEMP/local-translator"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec local-translator-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec local-translator-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18523([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-local-translator/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install local-translator'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec local-translator-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18523' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n local-translator-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled and
  any(.environment.exposed[]; .name == "LANGUAGES" and (.services | sort) == ["engine","models"]))' >/dev/null

for phase in install restart; do
  echo "Checking native $arch services after $phase"
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  for service in engine models web; do
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
      .HostConfig.ReadonlyRootfs and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "${app}_engine_1" | jq -e '.[0] |
    (.NetworkSettings.Networks | length == 1) and
    any(.Mounts[]; .Destination == "/models" and .RW == false)' >/dev/null
  for attempt in {1..240}; do
    state=$(host docker inspect -f '{{.State.Health.Status}}' "${app}_engine_1")
    [[ $state == healthy ]] && break
    if (( attempt % 12 == 0 )); then
      host docker exec "${app}_web_1" cat /status/setup.json || true
      echo
    fi
    sleep 3
  done
  [[ $state == healthy ]]
  test "$(host docker exec "${app}_engine_1" cat VERSION)" = 1.11.0
  host docker inspect "${app}_models_1" | jq -e '.[0].State | .Status == "exited" and .ExitCode == 0' >/dev/null
  host docker exec "${app}_web_1" cat /status/setup.json | jq -e '.state == "ready" and .done == 24' >/dev/null
  printf '%s\n' "$password" | python3 -u .github/tests/local-translator/browser.py "$domain" "$phase"
  current=$(host docker exec "${app}_engine_1" sh -ec 'stat -c "%n %Y %s" /models/*/model/model.bin /models/*.onnx' | sort)
  test "$(wc -l <<< "$current")" -eq 24
  if [[ $phase == install ]]; then
    before="$current"
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  else
    test "$before" = "$current"
    echo "Verified all model files survived the Umbrel restart without replacement on $arch"
  fi
done
