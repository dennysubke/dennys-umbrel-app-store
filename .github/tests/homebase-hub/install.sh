#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10
docker run -d --name web --network library --ip 172.26.31.10 --cap-drop ALL --cap-add CHOWN --cap-add SETUID --cap-add SETGID --cap-add DAC_OVERRIDE --cap-add NET_BIND_SERVICE --security-opt no-new-privileges ghcr.io/jackpison/homebase-hub:1.90.2@sha256:11dfa3447ab9fb1589de441ee36a4c9a84d7d5bd5650b25c937c20bda2437c80
curl -fs --retry 40 --retry-connrefused --retry-delay 1 "$origin/web/hub/core/assets/speculation-rules.json" -o /dev/null
python scenario.py "$origin"
