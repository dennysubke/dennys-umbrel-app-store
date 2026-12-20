#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Chatwoot check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-chatwoot
fixture="$RUNNER_TEMP/chatwoot"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec chatwoot-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec chatwoot-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18520([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-chatwoot/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Chatwoot'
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
       timeout 12 docker exec chatwoot-host umbreld client user.exists.query >/dev/null 2>&1; then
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
# On rollback the containers disappear. Keep only startup diagnostics in
# the private test fixture so that the original failure remains visible.
watch_setup() {
  while true; do
    if host docker inspect -f '{{.State.Running}}' "${app}_setup_1" 2>/dev/null | grep -q true; then
      host docker logs -f "${app}_setup_1" >"$fixture/setup.log" 2>&1 || true
      return
    fi
    sleep 2
  done
}
watch_setup &
watch_pid=$!
trap 'kill "$server_pid" "$watch_pid" 2>/dev/null || true' EXIT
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
    if [[ -s $fixture/setup.log ]]; then
      tr '\r' '\n' < "$fixture/setup.log" | grep -Eiv 'password|secret|token|key|authorization|credentials|smtp|cookie' |
        tail -35 | sed -E 's/[a-zA-Z0-9_-]{20,}/[redacted]/g' | cut -c1-200 >&2 || true
    fi
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 18520' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n chatwoot-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled and
  (.environment.exposed | length == 10 and all(.[]; (.services | sort) == ["web","worker"])))' >/dev/null
admin="Test!4$(openssl rand -hex 14)"
echo "::add-mask::$admin"
for phase in install restart; do
  for attempt in {1..120}; do
    state=$(host docker inspect -f '{{.State.Health.Status}}' "${app}_web_1" 2>/dev/null || true)
    [[ $state == healthy ]] && break
    sleep 2
  done
  [[ $state == healthy ]]
  echo "Checking native $arch services after $phase"
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  host docker inspect "${app}_setup_1" | jq -e '.[0].State | .Status == "exited" and .ExitCode == 0' >/dev/null
  for service in postgres redis web worker; do
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      .Config.User == "1000:1000" and .State.Running and
      ((.State.Health.Status // "healthy") == "healthy") and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  for service in web worker; do
    host docker inspect "${app}_${service}_1" | jq -e 'any(.[0].Mounts[];
      .Destination == "/app/storage" and .RW and (.Source | endswith("/data/attachments")))' >/dev/null
    host docker exec "${app}_${service}_1" sh -ec '
      test -w /app/storage && test -w /app/tmp || { id; ls -ld /app/storage /app/tmp; exit 1; }
    '
  done
  if [[ $phase == restart ]]; then
    # Deliver only to a disposable inbox on the app's own Docker network.
    host docker run -d --name chatwoot-mail --network "${app}_frontend" \
      axllent/mailpit@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d >/dev/null
    for service in web worker; do
      test "$(host docker exec "${app}_${service}_1" printenv SMTP_ADDRESS)" = chatwoot-mail
    done
  fi
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/chatwoot/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    # Saving environment settings initiates an asynchronous stop/start.
    old=$(host docker inspect -f '{{.Id}}' "${app}_web_1")
    umbrel apps.setSettings.mutate --appId "$app" --environment '[
      {"name":"SMTP_ADDRESS","value":"chatwoot-mail"},
      {"name":"SMTP_PORT","value":"1025"},
      {"name":"MAILER_SENDER_EMAIL","value":"support@example.org"}
    ]' >/dev/null
    for attempt in {1..100}; do
      new=$(host docker inspect -f '{{.Id}}' "${app}_web_1" 2>/dev/null || true)
      if [[ -n $new && "$old" != "$new" ]] && umbrel apps.state.query --appId "$app" |
        jq -e '.state == "ready" or .state == "running"' >/dev/null; then break; fi
      sleep 3
    done
    [[ -n $new && "$old" != "$new" ]]
  fi
done
for attempt in {1..40}; do
  if host docker exec "${app}_web_1" wget -qO- http://chatwoot-mail:8025/api/v1/messages |
    jq -e 'any(.messages[]; .From.Address == "support@example.org" and .To[0].Address == "owner@example.org" and (.Subject | test("password";"i")))' >/dev/null; then
    echo "Verified SMTP delivery by the worker after restart on $arch"
    exit 0
  fi
  sleep 2
done
echo 'The test mailbox did not receive a password reset email' >&2
exit 1
