#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
export ENCRYPTION_KEY="$(openssl rand -hex 32)"
export BETTER_AUTH_SECRET="$(openssl rand -base64 36)"
trap 'docker rm -fv vault-test >/dev/null' EXIT
docker run -d --name vault-test --security-opt no-new-privileges --cap-drop ALL --cap-add CHOWN --cap-add SETUID --cap-add SETGID --cap-add DAC_OVERRIDE --tmpfs /data:mode=0755 -p 127.0.0.1:6955:3000 -e DISABLE_HTTPS=true -e BETTER_AUTH_URL=http://127.0.0.1:6955 -e ENCRYPTION_KEY -e BETTER_AUTH_SECRET skyfay/dbackup:v5.1.0@sha256:eb3e9e3814b06de78e38767e4fe7180c8662bd4c57c28c2056b99f856ccc1634
curl -fsS --retry 18 --retry-all-errors --retry-max-time 130 http://127.0.0.1:6955/api/health -o /dev/null
docker exec -u 1001:1001 vault-test sh -ec 'mkdir -p /data/studio /data/archive; printf "%s" "Indigo ink, letterpress" > /data/studio/order.txt'
python scenario.py
docker exec -u 1001:1001 vault-test cmp /data/studio/order.txt /data/archive/restored/order.txt
