#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:6333
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e QDRANT__TELEMETRY_DISABLED=true -e QDRANT__SERVICE__ENABLE_CORS=false -e QDRANT__SERVICE__ENABLE_SNAPSHOT_URL_RECOVERY=false -e QDRANT__SERVICE__GRPC_PORT=6334 qdrant/qdrant:v1.21.0@sha256:2cbc4543e574deb7df55e41eea0acfe577765ed5c3eebd850e9b6000466aeb23
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/readyz" -o /dev/null
python scenario.py "$origin"
