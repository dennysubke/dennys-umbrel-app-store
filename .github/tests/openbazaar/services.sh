#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenBazaar host check failed at line %s\n" "$LINENO" >&2' ERR
phase=${1:?Missing test phase}
[[ $phase == install || $phase == restart ]]
app=denny-openbazaar
host() { docker exec openbazaar-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec openbazaar-host umbreld client "$@"; }

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

wait_for_service() {
  local name=$1
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

if [[ $phase == restart ]]; then
  umbrel apps.stop.mutate --appId "$app" >/dev/null
  umbrel apps.start.mutate --appId "$app" >/dev/null
fi

name="${app}_web_1"
wait_for_service "$name"
host docker inspect "$name" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
  .Config.User == "1000:1000" and .HostConfig.CapDrop == ["ALL"] and
  (.HostConfig.PortBindings | length == 0) and
  any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
  (.NetworkSettings.Networks | keys == ["denny-openbazaar_openbazaar"]) and
  any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/data/node"))) and
  (.Config.Cmd | index("testnet4") != null and index("--tor") != null and index("mainnet") == null)' >/dev/null
image=$(host docker inspect -f '{{.Image}}' "$name")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker exec "$name" ob-node --version | grep -F 'ob-node 0.1.0-alpha.25 '
host docker exec "$name" test -s /data/testnet4/vault.lock
if [[ $phase == restart ]]; then
  host docker exec "$name" test -s /data/testnet4/remote-devices.obv
  host docker exec "$name" test -s /data/testnet4/wallet-lock.obv
fi
