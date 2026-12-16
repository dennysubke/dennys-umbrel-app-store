#!/usr/bin/env bash
# Runs only on the disposable umbrelOS host in this workflow.
set -Eeuo pipefail
umask 077
scenario=$1
app=headscale
fixture="$RUNNER_TEMP/headscale"
git rev-parse HEAD:headscale
if grep -R -En 'denny-headscale|APP_DENNY_|3707[01]([^0-9]|$)' headscale; then
  echo 'A community value is still present in the official package' >&2
  exit 1
fi
host() { docker exec headscale-host "$@"; }
umbrel() { timeout --kill-after=5s 600 docker exec headscale-host umbreld client "$@"; }
hs() { host docker exec "${app}_headscale_1" /ko-app/headscale "$@"; }
diagnostics() {
  [[ -f "$fixture/install.log" ]] || return 0
  grep -Ei 'migration|validating|setup failed|error|failed|invalid|denied|exited|unhealthy' "$fixture/install.log" |
    grep -Eiv 'password|key|secret|token|authorization|cookie' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -25 | cut -c1-220 || true
}
trap 'echo "Headscale $scenario failed at line $LINENO" >&2; diagnostics' ERR
mkdir -p "$fixture/screens"
clients=()
cleanup() { kill "${clients[@]}" 2>/dev/null || true; }
trap cleanup EXIT
for i in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
store="/home/umbrel/umbrel/app-stores/getumbrel-umbrel-apps-github-53f74447"
host mkdir -p "$store"
tar -cf - "$app" | docker exec -i headscale-host tar -xf - -C "$store"
host chown -R 1000:1000 "$store/$app"
host test -s "$store/$app/umbrel-app.yml"
echo "Staged headscale in the disposable official store snapshot."
case "$(uname -m)" in
  x86_64) arch=amd64; checksum=c5913f5e0ffe507759df6bdc318c6668b808dd798dd48ccdb085403c3b702eb7 ;;
  aarch64) arch=arm64; checksum=76acc25127c51ea02241030e996e986144d8b9e1097140bba84bd37853ed0c28 ;;
  *) exit 1 ;;
esac
ts="tailscale_1.106.6_${arch}"
curl -fsSL --retry 3 "https://pkgs.tailscale.com/stable/$ts.tgz" -o "$fixture/ts.tgz"
echo "$checksum  $fixture/ts.tgz" | sha256sum -c -
tar -C "$fixture" -xzf "$fixture/ts.tgz"
echo "Installing $scenario on $arch"
for attempt in 1 2 3; do
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then break; fi
  if [[ $attempt == 3 ]] || ! grep -Eiq 'timeout|deadline exceeded|connection reset by peer' "$fixture/install.log"; then
    diagnostics
    exit 1
  fi
  sleep 15
done

enroll() {
  local name=$1 user_id=$2 server=$3 sock="$fixture/$1.sock"
  if [[ $user_id != from-browser ]]; then
    hs preauthkeys create --user "$user_id" --expiration 5m > "$fixture/$name.auth"
  fi
  TS_NO_LOGS_NO_SUPPORT=true "$fixture/$ts/tailscaled" --tun=userspace-networking --socket="$sock" \
    --statedir="$fixture/$name-state" --port=0 > "$fixture/$name.log" 2>&1 &
  clients+=("$!")
  for i in {1..30}; do [[ -S "$sock" ]] && break; sleep 1; done
  timeout 60 "$fixture/$ts/tailscale" --socket="$sock" up --hostname="$name" --login-server="$server" \
    --accept-dns=false --auth-key="file:$fixture/$name.auth"
  rm -f "$fixture/$name.auth"
  "$fixture/$ts/tailscale" --socket="$sock" status --json |
    jq -e '.BackendState == "Running" and (.TailscaleIPs | length > 0)' >/dev/null
  echo "Tailscale registered $name"
}

hs users create alex --display-name "Alex Morgan" >/dev/null
umbrel apps.list.query | jq -e 'any(.[]; .id == "headscale" and .appProxyAuth.enabled and (.environment.exposed | any(.[]; .name == "HEADSCALE_SERVER_URL" and (.services|sort) == ["headplane","headscale"])))' >/dev/null
echo "Confirmed the exposed Umbrel setting targets both services."
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n headscale-ci -i "$NODE_EXTRA_CA_CERTS"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.id == "headscale" and .version == "0.29.8" and .path == "/admin/machines" and .requiresHttps and .port == 37073 and .credentials.username == "admin" and (.credentials.password|length > 20)' "$fixture/details.json" >/dev/null
url=http://127.0.0.1:37072
for phase in install restart custom reset; do
  echo "Testing $phase"
  if [[ "$phase" == custom || "$phase" == reset ]]; then
    old_id=$(host docker inspect -f '{{.Id}}' headscale_headscale_1)
  fi
  if [[ "$phase" == custom ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"HEADSCALE_SERVER_URL","value":"https://vpn.example.org"}]' >/dev/null
  elif [[ "$phase" == reset ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[]' >/dev/null
  fi
  # setSettings schedules a restart in the background. The old container
  # can still be healthy when the setting mutation returns.
  if [[ "$phase" == custom || "$phase" == reset ]]; then
    for _ in {1..75}; do
      new_id=$(host docker inspect -f '{{.Id}}' headscale_headscale_1 2>/dev/null || true)
      if [[ -n "$new_id" && "$new_id" != "$old_id" ]] && umbrel apps.state.query --appId "$app" | jq -e '.state == "ready" or .state == "running"' >/dev/null; then break; fi
      sleep 2
    done
    [[ -n "$new_id" && "$new_id" != "$old_id" ]]
    umbrel apps.list.query | jq -e --arg phase "$phase" '.[] | select(.id == "headscale") | .environment.exposed[] | select(.name == "HEADSCALE_SERVER_URL") | if $phase == "custom" then .value == "https://vpn.example.org" else .value == null end' >/dev/null
    echo "Verified automatic restart and saved app setting after $phase."
  fi
  for service in headscale gateway headplane; do
    container="${app}_${service}_1"
    for i in {1..60}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$container" | jq -e '.[0] | .State.Health.Status == "healthy" and
      .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  server=$(host docker inspect headscale_headscale_1 | jq -er '.[0].Config.Env[] | select(startswith("HEADSCALE_SERVER_URL=")) | sub("^HEADSCALE_SERVER_URL=";"")')
  if [[ $phase == custom ]]; then
    test "$server" = https://vpn.example.org
  else
    [[ "$server" == http://*:37072 ]]
    if [[ $phase == install ]]; then default_url=$server; fi
    test "$server" = "$default_url"
  fi
  host docker inspect headscale_headplane_1 | jq -e --arg url "$server" --arg base "https://$domain:37073" '.[0].Config.Env | index("HEADSCALE_SERVER_URL="+$url)!=null and index("HEADPLANE_SERVER__BASE_URL="+$base)!=null and any(.[]; test("^HEADPLANE_SERVER__COOKIE_SECRET=[a-f0-9]{32}$"))' >/dev/null
  echo "Verified control URL, HTTPS dashboard URL, port and session secret after $phase."
  for host_header in 127.0.0.1:37072 "$domain:37072" vpn.example.org; do
    curl -fsS --max-time 10 -H "Host: $host_header" "$url/health" >/dev/null
  done
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$url/api/v1/user")" = 404
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$url/swagger")" = 404
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$url/admin/machines")" = 404
  if [[ "$phase" == install ]]; then
    hs users create sam --display-name "Sam Rivera" >/dev/null
    hs users create mia --display-name "Mia Chen" >/dev/null
    hs users create noah --display-name "Noah Taylor" >/dev/null
    enroll home-server 1 "$url"
    if [[ $arch == amd64 && $scenario == fresh ]]; then
      enroll studio-laptop 2 "$url"
      enroll living-room 3 "$url"
      enroll photo-backup 4 "$url"
    fi
    echo '{"groups":{"group:home":["alex@","mia@"],"group:studio":["sam@","noah@"]},"acls":[{"action":"accept","src":["group:home"],"dst":["group:home:*"]},{"action":"accept","src":["group:studio"],"dst":["group:studio:*"]},{"action":"accept","src":["group:studio"],"dst":["group:home:443"]}]}' |
      docker exec -i headscale-host docker exec -i "${app}_headscale_1" /ko-app/headscale policy set -f /dev/stdin
  fi
  hs policy get | grep -q 'group:home'
  hs users list -o json | jq -e 'any(.[]; .name == "alex")' >/dev/null
  hs nodes list -o json | jq -e 'any(.[]; .name == "home-server")' >/dev/null
  hs apikeys list -o json | jq -e 'length == 1' >/dev/null
  export EXPECTED_CONTROL="$server"
  printf '%s\n' "$password" | python3 -u "$GITHUB_WORKSPACE/.github/tests/verify-headscale/browser.py" "$domain" "$phase" "$fixture"
  if [[ "$phase" == install ]]; then
    hs users list -o json | jq -e 'any(.[]; .name == "jamie")' >/dev/null
    enroll travel-laptop from-browser "$url"
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" > "$fixture/install.log" 2>&1
  else
    hs nodes list -o json | jq -e 'any(.[]; .name == "travel-laptop")' >/dev/null
  fi
done
for service in headscale gateway headplane provision; do
  if host docker logs --tail 100 "${app}_${service}_1" 2>&1 | grep -Eiq 'panic:|fatal error|uncaught exception|level=(fatal|error)|"level":"error"| ERR '; then
    echo "$service emitted an error after startup" >&2
    exit 1
  fi
done
echo "Verified Headscale and Headplane installation, persisted data, restart and custom URL override/reset on $arch"
