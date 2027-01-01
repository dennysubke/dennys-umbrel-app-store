#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
docker pull ghcr.io/pigontech/inkvoice:0.9.1@sha256:d982e6e8e1258cc46b32fceff823de1efe30dc4be84c40459237a1e65b2c5a7d
trap 'docker rm -fv inkvoice-probe >/dev/null' EXIT
export ADMIN_PASS="$(openssl rand -hex 24)" JWT_SECRET="$(openssl rand -hex 48)"
docker run -d --name inkvoice-probe --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /app/data:uid=1000,gid=1000,mode=0700 -p 127.0.0.1:6951:3000 -e ADMIN_USER=admin -e ADMIN_PASS -e JWT_SECRET -e TRUST_PROXY=false -e HOST=0.0.0.0 -e PORT=3000 ghcr.io/pigontech/inkvoice:0.9.1@sha256:d982e6e8e1258cc46b32fceff823de1efe30dc4be84c40459237a1e65b2c5a7d
curl -fsS --retry 12 --retry-all-errors --retry-max-time 120 http://127.0.0.1:6951/health -o /dev/null
python scenario.py
