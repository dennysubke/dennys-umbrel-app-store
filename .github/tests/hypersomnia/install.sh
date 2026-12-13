#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Hypersomnia install check failed at line %s\n" "$LINENO" >&2' ERR
umask 077

app=denny-hypersomnia
fixture="${RUNNER_TEMP:?}/hypersomnia"
repo="$fixture/repositories/umbrel-apps.git"
list_file="$fixture/diagnostics/list.json"
namespace=hypersomnia-lan
lan_host=hs-lan-host
lan_peer=hs-lan-peer
namespace_created=false
veth_created=false
server_pid=
runner_user=$(id -un)
mkdir -p "$repo" "$fixture/browser" "$fixture/diagnostics"
host() { docker exec hypersomnia-host "$@"; }
umbrel() { host umbreld client "$@"; }
cleanup() {
  local result=$?
  [[ -z $server_pid ]] || kill "$server_pid" 2>/dev/null || true
  if [[ $namespace_created == true ]]; then sudo ip netns delete "$namespace" || true; fi
  if [[ $veth_created == true ]]; then sudo ip link delete "$lan_host" 2>/dev/null || true; fi
  exit "$result"
}
trap cleanup EXIT

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Hypersomnia'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-hypersomnia-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '
  select(.requiresHttps and .port == 8977) | {id, name, version, port, requiresHttps}
' > "$fixture/diagnostics/manifest.json"

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
expected_ip=$(host docker inspect "${app}_server_1" | jq -er '
  .[0].Config.Env[] | select(startswith("HYPERSOMNIA_ADVERTISE_ADDRESS=")) | split("=")[1]
')
python3 - "$expected_ip" <<'PY'
import ipaddress, sys
address = ipaddress.IPv4Address(sys.argv[1])
assert not (address.is_unspecified or address.is_loopback or address.is_multicast)
assert address not in ipaddress.IPv4Network("198.18.254.0/30")
PY
printf '%s %s\n' "$expected_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n hypersomnia-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

# Simulate a separate LAN computer. This namespace can route only to Umbrel's
# published IPv4, so neither curl nor Chromium can use a Docker bridge candidate.
# Umbrel's LAN ingress redirects incoming traffic in PREROUTING; a host-local
# request to the LAN address would bypass that route and its loopback listener.
sudo ip netns add "$namespace"
namespace_created=true
sudo ip link add "$lan_host" type veth peer name "$lan_peer"
veth_created=true
sudo ip link set "$lan_peer" netns "$namespace"
sudo ip address add 198.18.254.1/30 dev "$lan_host"
sudo ip link set "$lan_host" up
sudo ip netns exec "$namespace" ip address add 198.18.254.2/30 dev "$lan_peer"
sudo ip netns exec "$namespace" ip link set "$lan_peer" up
sudo ip netns exec "$namespace" ip link set lo up
sudo ip netns exec "$namespace" ip route add "$expected_ip/32" via 198.18.254.1 dev "$lan_peer"
sudo ip netns exec "$namespace" ip -j route > "$fixture/diagnostics/client-routes.json"
jq -e 'all(.[]; .dst != "default")' "$fixture/diagnostics/client-routes.json" >/dev/null
while read -r container_ip; do
  if sudo ip netns exec "$namespace" ip route get "$container_ip" >/dev/null 2>&1; then
    echo "The simulated LAN client unexpectedly has a route to container $container_ip" >&2
    exit 1
  fi
done < <(host docker inspect "${app}_server_1" | jq -r '.[0].NetworkSettings.Networks[].IPAddress')

origin="https://$domain:8977"
printf 'origin=%s\nexpected_server_ip=%s\n' "$origin" "$expected_ip" > "$fixture/diagnostics/origin.txt"
request() {
  sudo ip netns exec "$namespace" sudo -u "$runner_user" curl --noproxy '*' -sS \
    --cacert "$NODE_EXTRA_CA_CERTS" --connect-timeout 3 --max-time 10 "$@"
}
check_install() {
  local slots=$1 attempt part container ready=false runtime_ok=true actual_arch report
  for attempt in {1..90}; do
    : > "$list_file"
    : > "$fixture/diagnostics/list-validation-error.txt"
    if request --fail-with-body "$origin/server_list_json" -o "$list_file" \
       -D "$fixture/diagnostics/list-headers.txt" \
       --write-out 'http=%{http_code} remote_ip=%{remote_ip} ssl_verify=%{ssl_verify_result} seconds=%{time_total}\n' \
       > "$fixture/diagnostics/list-transport.txt" 2> "$fixture/diagnostics/list-curl-error.txt" && \
       jq -e --argjson slots "$slots" '
         length == 1 and .[0].name == "Hypersomnia on Umbrel" and
         .[0].server_version == "4.5.0" and .[0].slots == $slots and
         (.[0].browser_connect_string | length > 0) and
         (.[0].server_public_key | test("^[0-9a-f]{64}$"))
       ' "$list_file" >/dev/null 2> "$fixture/diagnostics/list-validation-error.txt"; then ready=true; break; fi
    sleep 2
  done
  if [[ $ready != true ]]; then
    printf 'Hypersomnia readiness failed for %s (LAN host %s, expected slots %s).\n' \
      "$origin" "$expected_ip" "$slots" >&2
    for diagnostic in list-transport.txt list-curl-error.txt list-validation-error.txt; do
      if [[ -f $fixture/diagnostics/$diagnostic ]]; then
        head -c 2000 "$fixture/diagnostics/$diagnostic" >&2
      fi
    done
    head -c 4000 "$list_file" >&2
    return 1
  fi
  request -f "$origin/" -o "$fixture/home.html"
  request -f "$origin/source" -o "$fixture/source.html"
  grep -Fq 'https://github.com/dennysubke/dennys-umbrel-app-store/tree/878257e27d0374da2e1ceed3d6d200e062faa5d1' "$fixture/source.html"
  if grep -Fq 'dennys-umbrel-app-store/releases/' "$fixture/source.html"; then return 1; fi
  request -f "$origin/game/local" -D "$fixture/game-headers.txt" -o "$fixture/game.html"
  grep -Eiq '^cross-origin-opener-policy: same-origin' "$fixture/game-headers.txt"
  grep -Eiq '^cross-origin-embedder-policy: require-corp' "$fixture/game-headers.txt"
  grep -Fq 'Hypersomnia.js' "$fixture/game.html"
  [[ $(request -o /dev/null -w '%{http_code}' "$origin/health") == 200 ]]
  [[ $(request -o /dev/null -w '%{http_code}' "$origin/admin") == 404 ]]

  for part in master server web; do
    container="${app}_${part}_1"
    # Keep only fields needed by these assertions; never dump arbitrary image
    # environment variables or the server private key into CI artifacts.
    host docker inspect "$container" | jq '
      .[0] | {
        Name,
        State: (.State | {Running, Status}),
        Config: {
          User: .Config.User,
          Env: ((.Config.Env // []) | map(select(
            startswith("HYPERSOMNIA_ADVERTISE_ADDRESS=") or
            startswith("HYPERSOMNIA_PRIVATE_MASTER=") or
            startswith("HYPERSOMNIA_LOCAL_NETWORK=")
          )))
        },
        HostConfig: (.HostConfig | {ReadonlyRootfs, Privileged, CapDrop, CapAdd, SecurityOpt, PortBindings}),
        Mounts: [.Mounts[] | {Type, Source, Destination, RW}],
        NetworkSettings: {Networks: .NetworkSettings.Networks}
      }
    ' > "$fixture/diagnostics/$part-inspect.json"
    if ! actual_arch=$(host docker exec "$container" uname -m); then actual_arch=exec-failed; fi
    report="$fixture/diagnostics/$part-checks.json"
    jq --arg role "$part" --arg ip "$expected_ip" --arg actual_arch "$actual_arch" \
      --arg expected_arch "$(uname -m)" '
      def caps: (. // []) | map(ascii_upcase | sub("^CAP_"; "")) | unique | sort;
      def check($actual; $expected): {actual: $actual, expected: $expected, passed: ($actual == $expected)};
      (if $role == "master" then ["denny-hypersomnia_control"]
       elif $role == "server" then ["denny-hypersomnia_control", "denny-hypersomnia_transport"]
       else ["denny-hypersomnia_control", "denny-hypersomnia_entrance"] end) as $networks |
      (.HostConfig.PortBindings // {}) as $ports |
      {
        running: check(.State.Running; true),
        readonly_root: check(.HostConfig.ReadonlyRootfs; true),
        unprivileged: check(.HostConfig.Privileged; false),
        user: check(.Config.User; "1000:1000"),
        capabilities_dropped: (check((.HostConfig.CapDrop | caps); ["ALL"]) + {raw: .HostConfig.CapDrop}),
        capabilities_added: (check((.HostConfig.CapAdd | caps);
          (if $role == "web" then ["NET_BIND_SERVICE"] else [] end)) + {raw: .HostConfig.CapAdd}),
        no_new_privileges: (check(
          any((.HostConfig.SecurityOpt // [])[]; test("^no-new-privileges([:=]true)?$")); true
        ) + {raw: .HostConfig.SecurityOpt}),
        docker_socket_mounts: check([.Mounts[] | select((.Source // "") | contains("docker.sock"))]; []),
        published_ports: (if $role == "server" then
          check(($ports | keys | sort); ["27016/udp", "8412/udp"])
        else check($ports; {}) end),
        networks: check((.NetworkSettings.Networks | keys | sort); $networks),
        native_architecture: check($actual_arch; $expected_arch)
      } + (if $role == "server" then {
        browser_udp_mapping: check([($ports["27016/udp"] // [])[] | .HostPort] | unique; ["27016"]),
        desktop_udp_mapping: check([($ports["8412/udp"] // [])[] | .HostPort] | unique; ["8412"])
      } else {} end)
    ' "$fixture/diagnostics/$part-inspect.json" > "$report"
    if [[ $part == server ]]; then
      jq --arg ip "$expected_ip" '
        {actual: (.Config.Env | map(split("=") | {key: .[0], value: (.[1:] | join("="))}) | from_entries),
         expected: {HYPERSOMNIA_ADVERTISE_ADDRESS: $ip,
                    HYPERSOMNIA_PRIVATE_MASTER: "master:8430", HYPERSOMNIA_LOCAL_NETWORK: "on"}} |
        . + {passed: (.actual == .expected)}
      ' "$fixture/diagnostics/$part-inspect.json" > "$fixture/diagnostics/server-environment-check.json"
      if ! jq -e '.passed == true' "$fixture/diagnostics/server-environment-check.json" >/dev/null; then
        runtime_ok=false
        cat "$fixture/diagnostics/server-environment-check.json" >&2
      fi
    fi
    if ! jq -e 'all(.[]; .passed == true)' "$report" >/dev/null; then
      runtime_ok=false
      jq --arg container "$container" '{container: $container, failed_checks: with_entries(select(.value.passed != true))}' "$report" >&2
    fi
  done
  host docker network inspect "${app}_entrance" "${app}_control" "${app}_transport" |
    jq 'map({Name, Internal, Driver})' > "$fixture/diagnostics/networks.json"
  jq '
    map({key: .Name, value: .Internal}) | from_entries |
    {actual: ., expected: {"denny-hypersomnia_entrance": true,
                          "denny-hypersomnia_control": true, "denny-hypersomnia_transport": false}} |
    . + {passed: (.actual == .expected)}
  ' "$fixture/diagnostics/networks.json" > "$fixture/diagnostics/network-checks.json"
  if ! jq -e '.passed == true' "$fixture/diagnostics/network-checks.json" >/dev/null; then
    runtime_ok=false
    cat "$fixture/diagnostics/network-checks.json" >&2
  fi
  [[ $runtime_ok == true ]]
  for part in server master; do
    host docker exec "${app}_${part}_1" python3 -c '
import os, stat
s = os.stat("/data")
actual = (s.st_uid, s.st_gid, stat.S_IMODE(s.st_mode))
assert actual == (1000, 1000, 0o700), {"expected": (1000, 1000, 0o700), "actual": actual}
'
  done
}
check_install 16
jq -er '.[0].server_public_key' "$list_file" > "$fixture/server-public-key-before"

python_bin=$(command -v python3)
browser_check() {
  sudo ip netns exec "$namespace" sudo -u "$runner_user" \
    env NODE_EXTRA_CA_CERTS="$NODE_EXTRA_CA_CERTS" \
    "$python_bin" .github/tests/hypersomnia/browser.py "$origin" \
    --output "$fixture/browser/$1" --expected-server-ip "$expected_ip"
}
browser_check before-restart

# Change a real server preference so restart proves saved config was reloaded.
host docker exec "${app}_server_1" python3 -c '
import json
from pathlib import Path
path = Path("/data/user/conf.d/10-server.json")
config = json.loads(path.read_text())
config["server_start"]["slots"] = 12
path.write_text(json.dumps(config, indent=2) + "\n")
'
host docker exec "${app}_server_1" cat /data/user/conf.d/10-server.json > "$fixture/config-before.json"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_install 12
jq -er '.[0].server_public_key' "$list_file" > "$fixture/server-public-key-after"
cmp "$fixture/server-public-key-before" "$fixture/server-public-key-after"
host docker exec "${app}_server_1" cat /data/user/conf.d/10-server.json > "$fixture/config-after.json"
cmp "$fixture/config-before.json" "$fixture/config-after.json"
browser_check after-restart
echo "Verified Hypersomnia install, private LAN gameplay and persistent identity/config on $(uname -m)."
