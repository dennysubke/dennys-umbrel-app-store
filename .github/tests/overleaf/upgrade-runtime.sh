#!/usr/bin/env bash
# Disposable 4.2.8 -> candidate 4.2.9 runtime/CLSI test. No host app data is used.
# Requires Docker Compose, Python 3, PyYAML and pypdf. Intended for amd64 CI.
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
python3 -c 'import yaml, pypdf'
docker info >/dev/null
[[ "$(docker info --format '{{.Architecture}}')" =~ ^(x86_64|amd64)$ ]] || {
  echo 'The official Overleaf image requires an amd64 Docker host.' >&2; exit 1;
}
task_tmp="$(mktemp -d -t overleaf-upgrade.XXXXXX)"
test_id="overleaf-upgrade-review-$(date +%s)-$$"
output_dir="${OVERLEAF_TEST_OUTPUT_DIR:-${task_tmp}/outputs}"
mkdir -p "$output_dir"
active_compose="${task_tmp}/baseline.yml"

python3 - "$repo_root" "$task_tmp" <<'PY'
import copy, pathlib, sys, yaml
root, target = map(pathlib.Path, sys.argv[1:])
compose = yaml.safe_load((root / 'denny-overleaf/docker-compose.yml').read_text())
compose.pop('version', None)
compose['services'].pop('app_proxy')
compose['volumes'] = {name: {} for name in ('web_data', 'mongo_data', 'redis_data')}
for name in ('web', 'mongo', 'redis'):
    service = compose['services'][name]
    service.pop('ports', None)
    service.pop('container_name', None)
    container_path = {'web': '/var/lib/sharelatex', 'mongo': '/data/db', 'redis': '/data'}[name]
    service['volumes'] = [f'{name}_data:{container_path}', f'{target}:/review:ro']
compose['services']['web']['volumes'].append(f'{root}/.github/tests/overleaf:/tests:ro')
compose['services']['mongo-init-replica']['volumes'] = [f'{root}/denny-overleaf/hooks/init-replica.js:/opt/overleaf/init-replica.js:ro']
candidate = compose['services']['web']['image']
assert candidate.startswith('sharelatex/sharelatex:4.2.9@sha256:'), candidate
(target / 'candidate.yml').write_text(yaml.safe_dump(compose, sort_keys=False))
baseline = copy.deepcopy(compose)
baseline['services']['web']['image'] = 'sharelatex/sharelatex:4.2.8@sha256:904776b0e0722ba4f44e5397cba33bfe9584488c74c0aa7accce96a2477b2761'
(target / 'baseline.yml').write_text(yaml.safe_dump(baseline, sort_keys=False))
PY

dc() { docker compose -p "$test_id" -f "$active_compose" "$@"; }
cleanup() {
  result=$?
  if (( result != 0 )); then dc logs --no-color --tail 60 >&2 || true; fi
  dc down --volumes --remove-orphans >/dev/null 2>&1 || true
  rm -rf -- "$task_tmp"
  exit "$result"
}
trap cleanup EXIT

check_pdf() {
  stage="$1"
  web_id="$(dc ps -q web)"
  docker cp "${web_id}:/var/lib/sharelatex/umbrel-review-fixture/output-${stage}.pdf" "${output_dir}/output-${stage}.pdf" >/dev/null
  python3 - "${output_dir}/output-${stage}.pdf" <<'PY'
from pypdf import PdfReader
import sys
reader = PdfReader(sys.argv[1])
assert len(reader.pages) >= 1
text = '\n'.join(page.extract_text() or '' for page in reader.pages)
assert 'UmbrelUpgradeFixture' in text, text
assert sum(len(page.images) for page in reader.pages) >= 1, 'Embedded binary image missing'
print('PASS: real CLSI PDF contains the project text and binary image.')
PY
}

check_state() {
  dc exec -T mongo mongo --quiet /review/check-mongo.js
  [[ "$(dc exec -T redis redis-cli --raw GET overleaf-review:project-state)" == "$redis_expected" ]]
}

docker version --format '{{json .}}' > "${output_dir}/docker-version.json"
dc config --quiet
dc up -d
dc exec -T web node /tests/compile-probe.cjs wait
dc exec -T web node /tests/compile-probe.cjs seed baseline
check_pdf baseline
dc exec -T web cat /var/lib/sharelatex/umbrel-review-fixture/fixture.json > "${task_tmp}/fixture.json"
python3 - "$task_tmp" <<'PY'
import json, pathlib, sys
directory = pathlib.Path(sys.argv[1])
fixture = json.loads((directory / 'fixture.json').read_text())
fixture['_id'] = fixture['projectId']
expected = json.dumps(fixture)
(directory / 'seed-mongo.js').write_text(
    'var expected = ' + expected + ';\n' +
    'assert.commandWorked(db.getSiblingDB("sharelatex").runCommand({insert:"review_projects", documents:[expected], writeConcern:{w:"majority"}})); quit(0);\n')
(directory / 'check-mongo.js').write_text(
    'var expected = ' + expected + ';\n' +
    'var found = db.getSiblingDB("sharelatex").review_projects.findOne({_id:expected._id});\n' +
    'assert(found, "Missing synthetic project metadata");\n' +
    'for (var key in expected) assert.eq(expected[key], found[key], key);\n' +
    'assert.eq(true, db.isMaster().ismaster); quit(0);\n')
PY
dc exec -T mongo mongo --quiet /review/seed-mongo.js
redis_expected="$(cat "${task_tmp}/fixture.json")"
dc exec -T redis redis-cli SET overleaf-review:project-state "$redis_expected" >/dev/null
dc exec -T redis redis-cli SAVE >/dev/null
check_state

# Recreate the containers with the candidate image; preserve every named volume.
dc down
active_compose="${task_tmp}/candidate.yml"
dc config --quiet
dc up -d
dc exec -T web node /tests/compile-probe.cjs wait
check_state
dc exec -T web node /tests/compile-probe.cjs verify candidate
check_pdf candidate

dc restart web
dc exec -T web node /tests/compile-probe.cjs wait
check_state
dc exec -T web node /tests/compile-probe.cjs verify restarted
check_pdf restarted
echo 'PASS: source/binary hashes, Mongo metadata, Redis state and real CLSI compilation survived upgrade and web restart.'
echo 'Scope: synthetic project/CLSI and persisted data; browser login, sharing and user history still require the Umbrel acceptance test.'
