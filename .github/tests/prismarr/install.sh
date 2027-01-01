#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal library
docker run -d --name dashboard --network library --security-opt no-new-privileges -e APP_ENV=prod -e PRISMARR_MERCURE_CORS_ORIGINS=http://localhost:7070 shoshuo/prismarr:1.4.0@sha256:25762724759c83cf65f54efa8b68467f81ab59c4d906232d9888fd1c7aeddc61
for attempt in {1..90}; do docker exec dashboard curl -fsS -o /dev/null http://127.0.0.1:7070/api/health 2>/dev/null && break; sleep 2; done
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.library.IPAddress}}' dashboard):7070"
