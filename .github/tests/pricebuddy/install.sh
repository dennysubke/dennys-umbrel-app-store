#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "pricebuddy check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-pricebuddy
fixture="$RUNNER_TEMP/pricebuddy"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec pricebuddy-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec pricebuddy-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])53844([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-pricebuddy/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install PriceBuddy'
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
       timeout 12 docker exec pricebuddy-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 53844 and .credentials.username == "admin@example.com"' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n pricebuddy-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
app_password=$(jq -er '.credentials.password | select(length == 64)' <<< "$details")
echo "::add-mask::$app_password"

ready() {
  local name image
  for service in db web scraper; do
    name=${app}_${service}_1
    for attempt in {1..90}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] |
      .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Config.Env[]; startswith("APP_USER_PASSWORD=") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "${app}_initialize_1" | jq -e '.[0].State.ExitCode == 0' >/dev/null
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  host docker exec -u www-data "$web" php artisan schedule:list | grep 'buddy:fetch-due'
  # Use Supervisor's process states. Laravel can change the CLI process title.
  for service in scheduler worker; do
    host docker logs "$web" 2>&1 | grep -F "$service entered RUNNING state" | tail -1
  done
  for service in web initialize; do
    if host docker logs "${app}_${service}_1" 2>&1 | grep -F -e "$app_password" -e 'DB_PASSWORD=' -e 'APP_KEY=' >/dev/null; then
      echo 'Unexpected credentials in startup log' >&2
      exit 1
    fi
  done
}

check_browser_service() {
  # Exercise the browser on a local fixture. No external shop or API key needed.
  host docker exec "$web" sh -ec 'mkdir -p /tmp/test-shop; echo "<title>Desk lamp</title><div id=price></div><script>document.getElementById(\"price\").textContent=19.95</script>" >/tmp/test-shop/index.html'
  host docker exec -d "$web" php -S 0.0.0.0:9011 -t /tmp/test-shop
  host docker exec "$web" curl -sS --retry 2 --retry-connrefused --max-time 10 http://127.0.0.1:9011/ >/dev/null
  local shop
  shop=$(host docker inspect "$web" | jq -er '.[0].NetworkSettings.Networks["denny-pricebuddy_browser"].IPAddress')
  host docker exec "$web" curl -sS --max-time 100 -G http://scraper:3000/api/article \
      --data-urlencode "url=http://$shop:9011/" --data-urlencode 'full-content=1' --data-urlencode 'cache=0' > "$fixture/response.json"
  if ! jq -e '.title == "Desk lamp" and (.fullContent | contains(">19.95<"))' "$fixture/response.json" >/dev/null; then
    jq -r '.detail[0].msg // "Missing rendered price"' "$fixture/response.json" | head -c 800
    return 1
  fi
  echo 'Browser rendered the fixture price with JavaScript'
}

rendered=false
for phase in install restart; do
  ready
  if [[ $phase == install ]]; then
    if check_browser_service; then rendered=true; fi
  fi
  docker exec -i pricebuddy-host docker exec -i -u www-data -e "PHASE=$phase" "$web" php <.github/tests/pricebuddy/product.php
  printf '%s\n%s\n' "$password" "$app_password" | python3 -u .github/tests/pricebuddy/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
[[ $rendered == true ]]
echo "Verified PriceBuddy on native $arch"
