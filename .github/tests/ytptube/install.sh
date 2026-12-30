#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "ytptube check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-ytptube
fixture="$RUNNER_TEMP/ytptube"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ytptube-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec ytptube-host umbreld client "$@"; }

service="${app}_app_1"
app_exec() { host docker exec "$service" "$@"; }
target=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
test -n "$target"
if [[ $SCENARIO == upgrade ]]; then
  # The last published 1.0.1 package, including its original database and volume layout.
  baseline=adb44021fc24da96d45c194d62570b338b09c584
  git fetch -q --depth=1 origin "$baseline"
  git archive "$baseline" "$app" umbrel-app-store.yml | tar -xf - -C "$repo"
else
  cp -R "$app" umbrel-app-store.yml "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ytptube'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' ytptube-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name ytptube-repo --network container:ytptube-host \
  --user "$(id -u):$(id -g)" --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$fixture/repositories:/fixture/repositories:ro" -v "$fixture/node_modules:/fixture/node_modules:ro" \
  -v "$fixture/url:/fixture/url" -v "$PWD/.github/tests/putzonaut/umbrel-git-server.cjs:/server.cjs:ro" \
  node:26.13.1-bookworm@sha256:893ea48106e988a5f91e69629d6472600daa9d0494adf7db87eb0b886ce82255 \
  node /server.cjs /fixture
# Only inspect the empty, disposable test host. Never dump a configured host's logs.
boot_errors() {
  host journalctl -u umbrel --no-pager -o cat -n 180 |
    grep -Ei 'error|exception|denied|cannot|failed to|unsupported|not found|refused|already in use|^ *at ' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -32 | cut -c1-220 || true
}
wait_for_umbrel() {
  local deadline=$((SECONDS + $1))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null "http://$host_ip/" 2>/dev/null &&
       timeout 12 docker exec ytptube-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel 85; then
  echo 'The empty test host is still unavailable. Checking services before a restart.'
  host systemctl is-active docker umbrel avahi-daemon || true
  host systemctl show umbrel -p NRestarts -p ExecMainStatus || true
  boot_errors
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel 45; then
    host systemctl --failed --no-pager || true
    boot_errors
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
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"

wait_ready() {
  local previous=${1:-none} state
  for attempt in {1..150}; do
    state=$(host docker inspect -f '{{.Id}} {{.State.Health.Status}}' "$service" 2>/dev/null || true)
    if [[ $state == *" healthy" && ${state%% *} != "$previous" ]]; then return 0; fi
    sleep 2
  done
  echo "Timed out waiting for $service ($state)" >&2
  host docker logs "$service" 2>&1 | grep -Ei 'error|failed|exception|denied|invalid|unhealthy' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[A-Za-z0-9_-]{24,}/[redacted]/g' | tail -20 | cut -c1-180 || true
  return 1
}
wait_ready
if [[ $SCENARIO == upgrade ]]; then
  app_exec test -s /config/ytptube.db
  app_exec sh -ec 'echo keep > /downloads/existing.mp4; echo "# keep" > /config/.env'
  db_inode=$(app_exec stat -c %i /config/ytptube.db)
  cp -R "$app/." "$repo/$app/"
  git -C "$repo" add "$app"
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "Offer YTPTube $target"
  store_url=$(cat "$fixture/url")
  umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
  umbrel apps.updates.query | jq -e --arg id "$app" --arg v "$target" 'any(.[]; .id == $id and .version == $v)' >/dev/null
  echo "Upgrading YTPTube 1.0.1 to $target with existing data"
  umbrel apps.update.mutate --appId "$app" >/dev/null
  wait_ready
  test "$db_inode" = "$(app_exec stat -c %i /config/ytptube.db)"
  app_exec grep -Fxq keep /downloads/existing.mp4
  app_exec grep -Fxq '# keep' /config/.env
fi

umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e --arg v "$target" '.version == $v and .port == 8562 and .credentials.username == "admin" and
  (.credentials.password | length > 12)' "$fixture/details.json" >/dev/null
app_password=$(jq -r '.credentials.password' "$fixture/details.json")
echo "::add-mask::$app_password"
umbrel apps.list.query | jq -e --arg id "$app" 'any(.[]; .id == $id and .appProxyAuth.enabled and
  (.environment.exposed | any(.[]; .name == "YTP_YTDLP_VERSION" and .services == ["app"] and .value == null)))' >/dev/null
host docker inspect "$service" | jq -e '.[0] | .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings | length == 0) and .HostConfig.CapDrop == ["ALL"] and
  (.NetworkSettings.Networks | keys == ["denny-ytptube_ytptube"])' >/dev/null
image=$(host docker inspect -f '{{.Image}}' "$service")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$(host docker version -f '{{.Server.Arch}}')"
app_exec deno --version
app_exec sh -ec 'test -w /config/ytptube.db && test -w /downloads && test -w /tmp && test ! -f /tmp/existing.mp4'
check_api() {
  docker exec -i ytptube-host docker exec -i "$service" python - "$@" < .github/tests/ytptube/check.py
}
# Confirm the app password received by the container matches Umbrel's displayed credentials.
test "$(app_exec printenv YTP_AUTH_PASSWORD)" = "$app_password"
check_api download
if [[ $SCENARIO == fresh ]]; then
  # The exact experimental revision from yt-dlp PR 13515 is only used on the disposable host.
  sabr=coletdjnz/yt-dlp-dev@886098f1a983c3224469f9a56cfb92d7cb4fab99
  for selection in "$sabr" ""; do
    previous=$(host docker inspect -f '{{.Id}}' "$service")
    settings=$(jq -cn --arg v "$selection" 'if $v == "" then [] else [{name:"YTP_YTDLP_VERSION",value:$v}] end')
    umbrel apps.setSettings.mutate --appId "$app" --environment "$settings" >/dev/null
    wait_ready "$previous"
    check_api selection "$selection"
  done
fi
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
wait_ready
check_api restart
echo "YTPTube $target passed $SCENARIO on $(uname -m)"
