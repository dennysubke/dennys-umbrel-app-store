#!/usr/bin/env bash
# Runs only on the disposable umbrelOS host in this workflow.
set -Eeuo pipefail
umask 077
scenario=$1
app=denny-headscale
fixture="$RUNNER_TEMP/headscale"
repo="$fixture/repositories/umbrel-apps.git"
case "$scenario" in
  upgrade) baseline=ab16a8733833f137bc53c63a2a6993080b5b1ca1 ;; # 0.26.1
  patch) baseline=3ae25e04414db08a6c973428cc29c73819f4fd4a ;; # 0.29.8
  fresh) baseline= ;;
  *) exit 2 ;;
esac
target_version=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
test -n "$target_version"
state="/home/umbrel/umbrel/app-data/$app"
host() { docker exec headscale-host "$@"; }
umbrel() { timeout --kill-after=5s 600 docker exec headscale-host umbreld client "$@"; }
hs() { host docker exec "${app}_headscale_1" /ko-app/headscale "$@"; }
commit_fixture() {
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
diagnostics() {
  grep -Ei 'migration|validating|setup failed|error|failed|invalid|denied|exited|unhealthy' "$fixture/install.log" |
    grep -Eiv 'password|key|secret|token|authorization|cookie' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -25 | cut -c1-220 || true
}
trap 'echo "Headscale $scenario failed at line $LINENO" >&2; diagnostics' ERR
mkdir -p "$repo" "$fixture/screens"
if git grep -nE '(^|[^0-9])3707[01]([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-headscale/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi
if [[ -n $baseline ]]; then
  git fetch -q --depth=1 origin "$baseline"
  git archive "$baseline" "$app" umbrel-app-store.yml | tar -xf - -C "$repo"
else
  cp -R "$app" umbrel-app-store.yml "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
commit_fixture "Install $scenario fixture"
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
clients=()
cleanup() {
  kill "$server_pid" "${clients[@]}" 2>/dev/null || true
}
trap cleanup EXIT
for i in {1..100}; do
  if [[ -s "$fixture/url" ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
store_url=$(cat "$fixture/url")
umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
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

if [[ -n $baseline ]]; then
  for i in {1..80}; do if hs users list >/dev/null 2>&1; then break; fi; sleep 2; done
  hs users create alex >/dev/null
  oldip=$(host docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "${app}_headscale_1")
  enroll studio-pc 1 "http://$oldip:8080"
  olddir=lib
  if [[ $scenario == patch ]]; then olddir=data/current; fi
  oldkey=$(host sha256sum "$state/$olddir/noise_private.key" | cut -d' ' -f1)
  host sed -i 's|^server_url: .*|server_url: http://127.0.0.1:37070|' "$state/config/config.yaml"
  cp -R "$app/." "$repo/$app/"
  commit_fixture 'Offer the new Headscale version'
  umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
  umbrel apps.updates.query | jq -e --arg id "$app" --arg version "$target_version" 'any(.[]; .id == $id and .version == $version)' >/dev/null
  echo "Updating to $target_version with a user and registered machine"
  umbrel apps.update.mutate --appId "$app" > "$fixture/install.log" 2>&1
  if [[ $scenario == upgrade ]]; then host test -s "$state/lib/db.sqlite"; fi
  host test -s "$state/data/current/db.sqlite"
  test "$oldkey" = "$(host sha256sum "$state/data/current/noise_private.key" | cut -d' ' -f1)"
  hs nodes list -o json | jq -e 'any(.[]; .name == "studio-pc")' >/dev/null
  host grep -Fxq 'server_url: http://127.0.0.1:37070' "$state/config/config.yaml"
  host docker inspect "${app}_headscale_1" | jq -e '.[0].Config.Env | index("HEADSCALE_SERVER_URL=http://127.0.0.1:37070") != null' >/dev/null
  echo "Verified original server key, machine, database and custom URL"
else
  hs users create alex --display-name "Alex Morgan" >/dev/null
fi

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
jq -e --arg version "$target_version" '.id == "denny-headscale" and .version == $version and .path == "/admin/machines" and .requiresHttps and .port == 37071 and .credentials.username == "admin" and (.credentials.password|length > 20)' "$fixture/details.json" >/dev/null
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled and (.environment.exposed | any(.[]; .name == "HEADSCALE_SERVER_URL" and (.services|sort) == ["headplane","headscale"])))' >/dev/null
url=http://127.0.0.1:37070
for phase in install restart custom reset; do
  echo "Testing $phase"
  if [[ "$phase" == custom || "$phase" == reset ]]; then
    old_id=$(host docker inspect -f '{{.Id}}' "${app}_headscale_1")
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
      new_id=$(host docker inspect -f '{{.Id}}' "${app}_headscale_1" 2>/dev/null || true)
      if [[ -n "$new_id" && "$new_id" != "$old_id" ]] && umbrel apps.state.query --appId "$app" | jq -e '.state == "ready" or .state == "running"' >/dev/null; then break; fi
      sleep 2
    done
    [[ -n "$new_id" && "$new_id" != "$old_id" ]]
    umbrel apps.list.query | jq -e --arg phase "$phase" '.[] | select(.id == "denny-headscale") | .environment.exposed[] | select(.name == "HEADSCALE_SERVER_URL") | if $phase == "custom" then .value == "https://vpn.example.org" else .value == null end' >/dev/null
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
  server=$(host docker inspect "${app}_headscale_1" | jq -er '.[0].Config.Env[] | select(startswith("HEADSCALE_SERVER_URL=")) | sub("^HEADSCALE_SERVER_URL=";"")')
  if [[ $phase == custom ]]; then
    test "$server" = https://vpn.example.org
  else
    [[ "$server" == http://*:37070 ]]
    if [[ $phase == install ]]; then default_url=$server; fi
    test "$server" = "$default_url"
  fi
  host docker inspect "${app}_headplane_1" | jq -e --arg url "$server" --arg base "https://$domain:37071" '.[0].Config.Env | index("HEADSCALE_SERVER_URL="+$url)!=null and index("HEADPLANE_SERVER__BASE_URL="+$base)!=null and any(.[]; test("^HEADPLANE_SERVER__COOKIE_SECRET=[a-f0-9]{32}$"))' >/dev/null
  host docker inspect "${app}_headscale_1" | jq -e --arg root "$state/data" '
    .[0] | (.Config.Env | index("HEADSCALE_CONFIG=/etc/umbrel/config.yaml") != null)
      and any(.Mounts[]; .Destination == "/var/lib/headscale" and .Source == ($root+"/current"))
      and any(.Mounts[]; .Destination == "/etc/umbrel" and .Source == ($root+"/runtime") and (.RW | not))' >/dev/null
  echo "Verified control URL, HTTPS dashboard URL, port and session secret after $phase."
  for host_header in 127.0.0.1:37070 "$domain:37070" vpn.example.org; do
    curl -fsS --max-time 10 -H "Host: $host_header" "$url/health" >/dev/null
  done
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$url/api/v1/user")" = 404
  test "$(curl -sS -o /dev/null -w '%{http_code}' "$url/swagger")" = 404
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
  printf '%s\n' "$password" | python3 -u .github/tests/headscale/browser.py "$domain" "$phase" "$fixture"
  if [[ "$phase" == install ]]; then
    hs users list -o json | jq -e 'any(.[]; .name == "jamie")' >/dev/null
    enroll travel-laptop from-browser "$url"
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" > "$fixture/install.log" 2>&1
  else
    hs nodes list -o json | jq -e 'any(.[]; .name == "travel-laptop")' >/dev/null
  fi
done
echo "Verified Headscale and Headplane after $scenario and a full restart on $arch"
