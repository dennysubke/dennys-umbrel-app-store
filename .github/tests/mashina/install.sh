#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8000
export MASHINA_BOOTSTRAP_TOKEN=$(openssl rand -hex 32)
docker run -d --name web --network library --ip 172.26.31.10 --user 10001:10001 --security-opt no-new-privileges --cap-drop ALL --read-only --tmpfs /tmp:size=128m,mode=1777 --tmpfs /app/data:uid=10001,gid=10001,mode=0700 -e MASHINA_BOOTSTRAP_TOKEN -e MASHINA_ORIGIN="$origin" -e MASHINA_SECURE_COOKIES=0 ghcr.io/kosavan/mashina:1.24.0@sha256:9419e9c8f36381eb11a7589ecc6b5a3d3513a3190b25eb70990266fb3afe1753
curl -fs --retry 55 --retry-connrefused --retry-delay 1 "$origin/api/v1/health" -o /dev/null
python scenario.py "$origin"
