#!/usr/bin/env bash
set -euo pipefail
umbrel() { docker exec cryptpad-host umbreld client "$@"; }
for attempt in $(seq 1 100); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name CryptPad --password disposable-umbrel-ci >/dev/null
fixture="$RUNNER_TEMP/cryptpad-store"
repository="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repository"
cp -a official-candidate/cryptpad "$repository/"
printf '%s\n' 'id: cryptpad' 'name: CryptPad test repository' > "$repository/umbrel-app-store.yml"
git -C "$repository" init -q --initial-branch=main
git -C "$repository" add .
git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test CryptPad package'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId cryptpad
umbrel apps.list.query | jq -e 'any(.[]; .id == "cryptpad" and .requiresHttps == true)' >/dev/null
for attempt in $(seq 1 90); do
  if curl -kfsS --noproxy '*' https://127.0.0.1:3790/api/config 2>/dev/null | grep -q 'httpSafeOrigin'; then break; fi
  restarts=$(docker exec cryptpad-host docker inspect --format '{{.RestartCount}}' cryptpad_cryptpad_1 2>/dev/null || true)
  if [[ ${restarts:-0} -gt 1 ]]; then echo 'The CryptPad server has restarted twice during setup.' >&2; exit 1; fi
  sleep 3
done
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$RUNNER_TEMP/cryptpad-ca.crt"
curl --cacert "$RUNNER_TEMP/cryptpad-ca.crt" -fsS https://127.0.0.1:3790/api/config > "$RUNNER_TEMP/cryptpad-config.js"
test "$(docker exec cryptpad-host docker exec cryptpad_cryptpad_1 id -u)" = '4001'
# Upstream prints this only on an instance awaiting its first administrator.
docker exec cryptpad-host docker logs cryptpad_cryptpad_1 2>&1 | grep -E '/install/#[0-9a-f]{64}' > /dev/null
