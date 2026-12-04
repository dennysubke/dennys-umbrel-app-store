#!/usr/bin/env bash
# Isolated integration test for the real MongoDB initializer and restart safety.
# This does not claim to test Overleaf's own migrations or LaTeX compilation.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
docker info >/dev/null
test_id="overleaf-replica-review-$(date +%s)-$$"
container_id="${test_id}-mongo"
mongo_image="$(python3 - "$repo_root" <<'PY'
import pathlib, sys, yaml
compose = yaml.safe_load((pathlib.Path(sys.argv[1]) / 'denny-overleaf/docker-compose.yml').read_text())
server = compose['services']['mongo']['image']
assert server == compose['services']['mongo-init-replica']['image']
print(server)
PY
)"

cleanup() {
  result=$?
  if (( result != 0 )); then docker logs --tail 60 "$container_id" >&2 || true; fi
  docker rm -f -v "$container_id" >/dev/null 2>&1 || true
  docker volume rm "$test_id" >/dev/null 2>&1 || true
  docker network rm "$test_id" >/dev/null 2>&1 || true
  exit "$result"
}
trap cleanup EXIT

docker network create "$test_id" >/dev/null
docker volume create "$test_id" >/dev/null
docker run -d --name "$container_id" --hostname mongo --network "$test_id" \
  --network-alias mongo --mount "type=volume,source=${test_id},target=/data/db" \
  "$mongo_image" --replSet overleaf --bind_ip_all >/dev/null

wait_for_mongo() {
  for ((attempt=0; attempt<60; attempt++)); do
    if docker exec "$container_id" mongo --quiet --eval \
      'quit(db.adminCommand({ping: 1}).ok === 1 ? 0 : 1)' >/dev/null 2>&1; then return; fi
    sleep 1
  done
  echo 'MongoDB did not respond within 60 seconds.' >&2
  return 1
}

initialize() {
  docker run --rm --network "$test_id" \
    --mount "type=bind,source=${repo_root}/denny-overleaf/hooks/init-replica.js,target=/review/init-replica.js,readonly" \
    "$mongo_image" mongo --host mongo --quiet /review/init-replica.js
}

replica_config() {
  docker exec "$container_id" mongo --quiet --eval \
    'var config = rs.conf(); config.term = Number(config.term); print(JSON.stringify(config))'
}

wait_for_mongo
initialize
docker exec "$container_id" mongo --quiet --eval \
  'assert.commandWorked(db.getSiblingDB("sharelatex").runCommand({insert: "review_probe", documents: [{_id: "persistent", value: "project-data-must-survive"}]}))'
config_before="$(replica_config)"

# Repeated initialization must neither reset the replica set nor remove records.
initialize
config_reinitialized="$(replica_config)"
python3 "${repo_root}/.github/tests/overleaf/replica_config.py" \
  "$config_before" "$config_reinitialized"
docker restart "$container_id" >/dev/null
wait_for_mongo
initialize
docker exec "$container_id" mongo --quiet --eval \
  'assert.eq("project-data-must-survive", db.getSiblingDB("sharelatex").review_probe.findOne({_id: "persistent"}).value); assert.eq(true, db.isMaster().ismaster)'
config_after="$(replica_config)"
python3 "${repo_root}/.github/tests/overleaf/replica_config.py" --after-restart \
  "$config_before" "$config_after"
echo 'PASS: fresh initialization, repeated initialization, restart, replica config and record persistence.'
