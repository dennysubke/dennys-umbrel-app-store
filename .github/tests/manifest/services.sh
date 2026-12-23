#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Manifest host check failed at line %s\n" "$LINENO" >&2' ERR
phase=${1:?Missing test phase}
[[ $phase == install || $phase == restart ]]
app=denny-manifest
host() { docker exec manifest-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec manifest-host umbreld client "$@"; }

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
  # Wait for the background recording write, then verify the same file after restart.
  for attempt in {1..20}; do
    recording=$(host docker exec "${app}_web_1" node -e '
      const fs = require("node:fs");
      const root = "/data/request-recordings";
      const file = fs.readdirSync(root, {recursive:true}).find(f => f.endsWith(".json.gz"));
      if (file) console.log(file);
    ')
    if [[ -n $recording ]]; then break; fi
    sleep 1
  done
  test -n "$recording"
  umbrel apps.stop.mutate --appId "$app" >/dev/null
  umbrel apps.start.mutate --appId "$app" >/dev/null
fi

for service in postgres web; do
  name="${app}_${service}_1"
  wait_for_service "$name"
  host docker inspect "$name" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and .Config.User == "1000:1000" and
    .HostConfig.CapDrop == ["ALL"] and (.HostConfig.PortBindings | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | has("denny-manifest_default") | not)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$name")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
done
host docker inspect "${app}_web_1" | jq -e '.[0] |
  .HostConfig.ReadonlyRootfs and any(.Mounts[];
  .Destination == "/data/request-recordings" and .RW and (.Source | endswith("/data/recordings")))' >/dev/null

if [[ $phase == restart ]]; then
  host docker exec "${app}_web_1" node -e '
    const fs = require("node:fs");
    const data = fs.readFileSync("/data/request-recordings/" + process.argv[1]);
    if (!data.length) process.exit(1);
  ' "$recording"
fi
