#!/usr/bin/env bash
# Isolated migration rehearsal: no host devices, Docker socket or production data.
set -euo pipefail
test_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
store_root="$(cd -- "${test_dir}/../../.." && pwd)"
old_image='gladysassistant/gladys:v4.48.0@sha256:536b970e67911effbc6f8ce7596c6b044630f24cc79706e05aa1b89f0ae665dd'
new_image="$(python3 - "${store_root}/denny-gladys/docker-compose.yml" <<'PY'
import sys, yaml
with open(sys.argv[1]) as source:
    print(yaml.safe_load(source)['services']['gladys']['image'])
PY
)"
docker info >/dev/null
review_volume="$(docker volume create --label purpose=gladys-migration-review)"
cleanup() { docker volume rm "${review_volume}" >/dev/null; }
trap cleanup EXIT
for review_image in "${old_image}" "${new_image}"; do
  docker pull "${review_image}"
done
run_migration() {
  docker run --rm --network none \
    --mount "type=volume,source=${review_volume},target=/review-data" \
    --mount "type=bind,source=${test_dir},target=/review,readonly" \
    -e NODE_ENV=production -e SQLITE_FILE_PATH=/review-data/gladys-production.db \
    --entrypoint node "$1" /review/migration.cjs "$2"
}
run_migration "${old_image}" seed
run_migration "${new_image}" verify
run_migration "${new_image}" verify
