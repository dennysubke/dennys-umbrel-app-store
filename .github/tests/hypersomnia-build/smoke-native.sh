#!/usr/bin/env bash
set -Eeuo pipefail

image=${1:?Runtime image required}
prefix="hypersomnia-build-${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-1}"
network="$prefix-network"
master="$prefix-master"
server="$prefix-server"
master_data="$prefix-master-data"
server_data="$prefix-server-data"
fixture=$(mktemp -d)
cleanup() {
  local result=$?
  if (( result != 0 )); then
    docker logs --tail 100 "$master" 2>&1 || true
    docker logs --tail 100 "$server" 2>&1 || true
  fi
  docker rm -f "$server" "$master" >/dev/null 2>&1 || true
  docker volume rm "$server_data" "$master_data" >/dev/null 2>&1 || true
  docker network rm "$network" >/dev/null 2>&1 || true
  rm -rf "$fixture"
  exit "$result"
}
trap cleanup EXIT

docker run --rm --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges \
  --tmpfs /tmp:uid=1000,gid=1000,mode=1777 \
  --tmpfs /data:uid=1000,gid=1000,mode=0700 \
  "$image" exec --version | tee "$fixture/version"
grep -Fq "${HYPERSOMNIA_VERSION:?}" "$fixture/version"

# No internet route: both processes must work with the private master alone.
docker network create --internal "$network" >/dev/null
docker volume create "$master_data" >/dev/null
docker volume create "$server_data" >/dev/null
common=(--detach --network "$network" --read-only --cap-drop ALL
  --security-opt no-new-privileges --tmpfs /tmp:uid=1000,gid=1000,mode=1777)
docker run "${common[@]}" --name "$master" --network-alias master \
  --mount "type=volume,source=$master_data,target=/data" "$image" master >/dev/null

wait_for_list() {
  local expected=$1 attempt
  for attempt in {1..90}; do
    [[ $(docker inspect --format '{{.State.Running}}' "$master") == true ]]
    if docker exec "$master" python3 -c '
import json, sys, urllib.request
with urllib.request.urlopen("http://127.0.0.1:8420/server_list_json", timeout=2) as response:
    servers = json.load(response)
assert isinstance(servers, list)
if sys.argv[1] == "empty":
    assert servers == []
else:
    assert any(server.get("name") == "Hypersomnia on Umbrel"
               and server.get("server_version", "").startswith(sys.argv[2])
               and server.get("browser_connect_string") for server in servers), servers
' "$expected" "$HYPERSOMNIA_VERSION" 2>/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo "Private master did not reach expected state: $expected" >&2
  return 1
}

wait_for_list empty
docker run "${common[@]}" --name "$server" \
  --env HYPERSOMNIA_PRIVATE_MASTER=master:8430 \
  --env HYPERSOMNIA_ADVERTISE_ADDRESS=127.0.0.1 \
  --env HYPERSOMNIA_ADVERTISE_PORT=27016 \
  --env HYPERSOMNIA_LOCAL_NETWORK=on \
  --mount "type=volume,source=$server_data,target=/data" "$image" server >/dev/null
wait_for_list registered
[[ $(docker inspect --format '{{.State.Running}}' "$server") == true ]]
docker exec "$server" python3 -c '
import json
from pathlib import Path
data = Path("/data/user/conf.d/10-server.json")
config = json.loads(data.read_text())
assert config["server"]["bots"] is True
assert config["server"]["server_name"] == "Hypersomnia on Umbrel"
print(data.read_text(), end="")
' > "$fixture/config-before.json"

docker stop --time 20 "$server" "$master" >/dev/null
docker start "$master" >/dev/null
docker start "$server" >/dev/null
wait_for_list registered
docker exec "$server" cat /data/user/conf.d/10-server.json > "$fixture/config-after.json"
cmp "$fixture/config-before.json" "$fixture/config-after.json"
for container in "$master" "$server"; do
  docker inspect "$container" | python3 -c '
import json, sys
c = json.load(sys.stdin)[0]
assert c["State"]["Running"] and c["Config"]["User"] == "1000:1000"
assert c["HostConfig"]["ReadonlyRootfs"] and not c["HostConfig"]["Privileged"]
'
done
echo "Verified native runtime, private server registration and persistent config on $(uname -m)."
