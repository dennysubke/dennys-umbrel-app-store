set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab cache; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked rajnandan1/kener:4.4.1@sha256:4d8ed10dc93422d7836c89440b5223992dd0d2dcafd2dbabb054ea7a7b852259
pull_checked redis:7.4.7-alpine@sha256:02f2cc4882f8bf87c79a220ac958f58c700bdec0dfb9b9ea61b62fb0e8f1bfcf
docker network create --internal studio
run() { docker run -d --network studio --cap-drop ALL --security-opt no-new-privileges "$@"; }
run --name cache --user 999:999 redis:7.4.7-alpine@sha256:02f2cc4882f8bf87c79a220ac958f58c700bdec0dfb9b9ea61b62fb0e8f1bfcf redis-server --appendonly yes
export KENER_SECRET_KEY=$(openssl rand -hex 32)
run --name lab --user 1000:1000 -e KENER_SECRET_KEY -e ORIGIN=http://127.0.0.1:3000 -e REDIS_URL=redis://cache:6379 -v "$PWD/.github/tests/kener/seed.ts:/app/src/lib/server/db/seedMonitorData.ts:ro" rajnandan1/kener:4.4.1@sha256:4d8ed10dc93422d7836c89440b5223992dd0d2dcafd2dbabb054ea7a7b852259
unset KENER_SECRET_KEY
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..90};do curl -fs "http://$ip:3000/healthcheck" -o /dev/null && break;sleep 1;done
curl -fs "http://$ip:3000/healthcheck" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; exit 1; }
python3 .github/tests/kener/browser.py http://127.0.0.1:3000 fresh "$ip"
