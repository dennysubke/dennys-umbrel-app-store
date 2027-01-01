#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal library
docker run -d --name dashboard --network library --security-opt no-new-privileges -e DISABLE_CADDY=true ghcr.io/aquantumofdonuts/mixarr:v3.0.3@sha256:31f33647b1f996f98af8b14c43762669c5713846ca08bef0fa7c7cb57eb7413e
for attempt in {1..90}; do docker exec dashboard curl -fsS -o /dev/null http://127.0.0.1:3005/api/health 2>/dev/null && break; sleep 2; done
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.library.IPAddress}}' dashboard):3000"
