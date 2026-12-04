#!/usr/bin/env bash
# CI-only native lifecycle smoke. Does not claim an application-database migration.
# Usage: bash .../umbrel-lifecycle.sh gladys|overleaf|vidbee <pinned-umbrelOS-image>
set -euo pipefail
umask 077
case "${1:-}" in gladys|overleaf|vidbee) app="denny-$1";; *) echo 'Expected gladys, overleaf or vidbee.' >&2; exit 2;; esac
image="${2:-}"
case "$image" in
  ghcr.io/getumbrel/umbrelos:2.0.0@sha256:7b1b5ecfe07f9e251dfc75ae2bc615bbb4c6cff72ca039f5646eb9c09dec0002) os_version=2.0.0;;
  ghcr.io/getumbrel/umbrelos:2.0.1@sha256:beced44fb3b31f44330785619d93b7ee34ceb6c8e638e765375f1d3ab406a299) os_version=2.0.1;;
  *) echo 'Expected the reviewed, digest-pinned umbrelOS 2.0.0 or 2.0.1 image.' >&2; exit 2;;
esac
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || {
  echo 'Run this privileged disposable-host test only on a GitHub-hosted CI runner.' >&2; exit 2;
}
if [[ $app == denny-overleaf && $(uname -m) != x86_64 ]]; then
  echo 'Official Overleaf image is amd64 only; this native test must use an amd64 runner.' >&2; exit 2
fi
test_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lifecycle-io.sh
source "$test_dir/lifecycle-io.sh"
root="$(cd -- "$test_dir/../../.." && pwd)"
state="$(mktemp -d "${RUNNER_TEMP:?}/umbrel-lifecycle-${app}-XXXXXXXX")"
host_name="review-${app}-$(basename "$state")"
evidence="${LIFECYCLE_EVIDENCE_DIR:-${RUNNER_TEMP}/community-pr-review/${app}-${os_version}}"
mkdir -p "$evidence"
server_pid=''
cleanup() {
  result=$?
  trap - EXIT
  if ((result != 0)); then
    docker logs --tail 100 "$host_name" > "$evidence/host-failure.log" 2>&1 || true
    docker exec "$host_name" docker ps -a > "$evidence/container-failure.log" 2>&1 || true
    docker exec "$host_name" findmnt > "$evidence/host-mounts.log" 2>&1 || true
    docker exec "$host_name" journalctl -u umbrel --no-pager -n 150 > "$evidence/umbrel-failure.log" 2>&1 || true
    for snapshot in readiness.log apps.json state.json containers.json gateway.json anonymous-headers; do
      if [[ -f $state/$snapshot ]]; then cp "$state/$snapshot" "$evidence/failure-$snapshot"; fi
    done
  fi
  # Names and volume ownership originate exclusively from this invocation.
  docker rm -f -v "$host_name" >/dev/null 2>&1 || true
  if [[ -n $server_pid ]]; then kill "$server_pid" 2>/dev/null || true; wait "$server_pid" 2>/dev/null || true; fi
  rm -rf -- "$state"
  exit "$result"
}
trap cleanup EXIT
host() { timeout 45 docker exec "$host_name" "$@"; }
umbrel() { host umbreld client "$@"; }

# Only /sys/fs/cgroup is a host-system bind. Application data and both inner
# Docker stores are fresh anonymous volumes; no production app paths are bound.
docker run -d --name "$host_name" --hostname umbrel --privileged --network host --cgroupns host \
  --tmpfs /run --tmpfs /run/lock -v /sys/fs/cgroup:/sys/fs/cgroup:rw \
  -v /home/umbrel/umbrel -v /var/lib/docker -v /var/lib/containerd \
  "$image" /sbin/init > "$evidence/host-id"
ready=false
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then ready=true; break; fi
  sleep 3
done
[[ $ready == true ]] || { echo 'umbrelOS did not become ready.' >&2; exit 1; }
[[ $(host docker info --format '{{.Driver}}') != vfs ]] || {
  echo 'Nested Docker requires overlay storage, not space-amplifying VFS.' >&2; exit 1;
}
umbrel user.register.mutate --name Community-Review --password synthetic-umbrel-review-password >/dev/null

# Serve only the candidate package through the existing read-only loopback Git
# helper. Register and install it through the real umbreld app-store API.
fixture="$state/store"
repository="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repository"
cp -a "$root/$app" "$repository/$app"
printf 'id: denny\nname: Disposable community review\n' > "$repository/umbrel-app-store.yml"
git -C "$repository" init -q --initial-branch=main
git -C "$repository" add .
git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Candidate under lifecycle review'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund --save-exact node-git-server@1.0.0 >/dev/null
node "$root/.github/tests/putzonaut/umbrel-git-server.cjs" "$fixture" > "$evidence/git-server.log" 2>&1 &
server_pid=$!
for attempt in {1..30}; do [[ -s $fixture/url ]] && break; sleep 1; done
[[ -s $fixture/url ]] || { echo 'Local fixture server failed.' >&2; exit 1; }
store_url="$(cat "$fixture/url")"
git ls-remote "$store_url" HEAD >/dev/null
timeout 180 docker exec "$host_name" umbreld client appStore.addRepository.mutate --url "$store_url" > "$evidence/repository.log"
timeout 1200 docker exec "$host_name" umbreld client apps.install.mutate --appId "$app" > "$evidence/install.log" 2>&1
domain="$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)"
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]] || { echo 'Unexpected native Umbrel hostname.' >&2; exit 1; }
case "$app" in
  denny-gladys) port=9212; http_path=/api/v1/ping; paths=(/var/lib/gladysassistant);;
  denny-overleaf) port=8063; http_path=/login; paths=(/home/umbrel/umbrel/app-data/denny-overleaf/data/sharelatex /home/umbrel/umbrel/app-data/denny-overleaf/data/mongo /home/umbrel/umbrel/app-data/denny-overleaf/data/redis);;
  denny-vidbee) port=3779; http_path=/; paths=(/home/umbrel/umbrel/app-data/denny-vidbee/data /home/umbrel/umbrel/home/Downloads/vidbee);;
esac
capture() {
  lifecycle_host_json apps.list.query > "$state/apps.json" || return 1
  lifecycle_host_json apps.state.query --appId "$app" > "$state/state.json" || return 1
  mapfile -t ids < <(host docker ps -aq --filter "label=com.docker.compose.project=$app")
  ((${#ids[@]} > 0)) || return 1
  host docker inspect "${ids[@]}" > "$state/containers.json" || return 1
  if [[ $app != denny-gladys ]]; then
    lifecycle_host_read "/home/umbrel/umbrel/app-data/$app/app-gateway.json" > "$state/gateway.json" || return 1
  fi
  python3 "$test_dir/lifecycle-check.py" "$root" "$app" "$state"
}
http_ready() {
  if [[ $app == denny-vidbee ]]; then
    # VidBee has no own login: prove internal health and require the public
    # Umbrel entrypoint to challenge an unauthenticated caller.
    host docker exec denny-vidbee_web_1 wget -qO- http://127.0.0.1:3000/ > "$state/response" || return 1
    host docker exec denny-vidbee_api_1 wget -qO- http://127.0.0.1:3100/health > "$state/api-response" || return 1
    status="$(curl --noproxy '*' --silent --show-error --max-time 10 \
      --resolve "$domain:$port:127.0.0.1" --output "$state/anonymous-response" \
      --dump-header "$state/anonymous-headers" --write-out '%{http_code}' \
      "http://$domain:$port/")" || return 1
    python3 - "$status" "$state/anonymous-headers" "$app" <<'PYAUTH' || return 1
import sys
from urllib.parse import urlsplit, parse_qs
status, headers, app = sys.argv[1:]
if status in ('401', '403'):
    raise SystemExit(0)
assert status in ('302', '303', '307', '308'), 'Anonymous request bypassed Umbrel authentication'
locations = [line.split(':', 1)[1].strip() for line in open(headers) if line.lower().startswith('location:')]
assert len(locations) == 1
target = urlsplit(locations[0])
assert target.path == '/app-auth' and parse_qs(target.query).get('app') == [app], 'Not an Umbrel app-auth redirect'
PYAUTH
    [[ -s $state/response && -s $state/api-response ]]
  else
    curl --noproxy '*' --fail --silent --show-error --location --max-redirs 3 --max-time 10 \
      --resolve "$domain:$port:127.0.0.1" "http://$domain:$port$http_path" > "$state/response" || return 1
    [[ -s $state/response ]]
  fi
}
wait_app() {
  for attempt in {1..100}; do
    if { capture && http_ready; } > "$state/readiness.log" 2>&1; then return 0; fi
    sleep 3
  done
  cat "$state/readiness.log" >&2
  echo 'Native app, service health or HTTP entrypoint did not become ready.' >&2
  return 1
}
compile_overleaf() {
  local mode="$1" stage="$2"
  # Copy through both Docker boundaries. The script's synthetic project lives
  # only in this freshly allocated inner host's sharelatex bind mount.
  lifecycle_host_write /tmp/review-compile.cjs < "$root/.github/tests/overleaf/compile-probe.cjs"
  host docker cp /tmp/review-compile.cjs denny-overleaf_web_1:/tmp/review-compile.cjs
  timeout 300 docker exec "$host_name" docker exec denny-overleaf_web_1 node /tmp/review-compile.cjs wait
  timeout 300 docker exec "$host_name" docker exec denny-overleaf_web_1 \
    node /tmp/review-compile.cjs "$mode" "$stage" > "$evidence/compile-$stage.log" 2>&1
  host docker cp "denny-overleaf_web_1:/var/lib/sharelatex/umbrel-review-fixture/output-$stage.pdf" \
    "/tmp/review-output-$stage.pdf"
  lifecycle_host_read "/tmp/review-output-$stage.pdf" > "$evidence/output-$stage.pdf"
  python3 - "$evidence/output-$stage.pdf" <<'PYPDF'
import sys
from pypdf import PdfReader
document = PdfReader(sys.argv[1])
assert len(document.pages) >= 1
text = '\n'.join(page.extract_text() or '' for page in document.pages)
assert 'UmbrelUpgradeFixture' in text, 'Native Overleaf PDF lost the project text'
assert sum(len(page.images) for page in document.pages) >= 1, 'Native Overleaf PDF lost its embedded image'
print('PASS: real CLSI compilation inside umbrelOS retained text and the embedded image')
PYPDF
}
wait_app
if [[ $app == denny-overleaf ]]; then compile_overleaf seed native-before; fi
cp "$state/apps.json" "$evidence/apps-before.json"
cp "$state/containers.json" "$evidence/containers-before.json"

marker=".umbrel-review-$(basename "$state")"
for path in "${paths[@]}"; do
  host sh -eu -c 'test -d "$1"; printf "%s\n" "$3" > "$1/$2"; sha256sum "$1/$2"' \
    sh "$path" "$marker" "synthetic-persistence:${app}:${path}:${marker}"
done > "$evidence/markers-before.sha256"
timeout 180 docker exec "$host_name" umbreld client apps.stop.mutate --appId "$app" >/dev/null
lifecycle_host_json apps.state.query --appId "$app" > "$state/stopped.json"
python3 - "$state/stopped.json" <<'PY'
import json, sys
assert json.load(open(sys.argv[1]))['state'] == 'stopped'
PY
timeout 180 docker exec "$host_name" umbreld client apps.start.mutate --appId "$app" >/dev/null
wait_app
if [[ $app == denny-overleaf ]]; then compile_overleaf verify native-after; fi
for path in "${paths[@]}"; do host sha256sum "$path/$marker"; done > "$evidence/markers-after.sha256"
cmp "$evidence/markers-before.sha256" "$evidence/markers-after.sha256"
cp "$state/apps.json" "$evidence/apps-after.json"
cp "$state/containers.json" "$evidence/containers-after.json"
if [[ $app != denny-gladys ]]; then cp "$state/gateway.json" "$evidence/gateway.json"; fi
if [[ $app == denny-vidbee ]]; then cp "$state/anonymous-headers" "$evidence/anonymous-headers.txt"; fi
printf 'PASS: %s on umbrelOS %s; native install, version/port, container health, HTTP, mount mapping and marker retention across stop/start.\n' "$app" "$os_version" | tee "$evidence/result.txt"
