#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:4000
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export UI_PASSWORD=$(openssl rand -hex 24)
export LITELLM_MASTER_KEY=sk-$(openssl rand -hex 32)
export LITELLM_SALT_KEY=$(openssl rand -hex 32)
export DATABASE_URL="postgresql://gateway:$POSTGRES_PASSWORD@db:5432/gateway"
docker run -d --name db --network library --ip 172.26.31.11 --user 70:70 --cap-drop ALL --security-opt no-new-privileges --tmpfs /var/lib/postgresql/data:uid=70,gid=70,mode=0700 --tmpfs /var/run/postgresql:uid=70,gid=70 -e POSTGRES_USER=gateway -e POSTGRES_PASSWORD postgres:16.16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93
timeout 45 bash -c 'until docker exec db pg_isready -h 127.0.0.1 -U gateway; do sleep 1; done'
docker run -d --name web --network library --ip 172.26.31.10 --user 65532:65532 --cap-drop ALL --security-opt no-new-privileges -e DATABASE_URL -e LITELLM_MASTER_KEY -e LITELLM_SALT_KEY -e UI_USERNAME=admin -e UI_PASSWORD -e STORE_MODEL_IN_DB=True -e LITELLM_LOCAL_MODEL_COST_MAP=True -e LITELLM_TELEMETRY=False ghcr.io/berriai/litellm:v1.116.0@sha256:3da50b8ad7c69c7188b1da1bde3c42f0b60d87abdf4d931a374e916dfc041c31 --port 4000
curl -fs --retry 110 --retry-connrefused --retry-delay 1 "$origin/health/liveliness" -o /dev/null || { docker ps -a --format '{{.Names}} {{.Status}}'; docker logs web 2>&1 | grep -oE '[a-zA-Z]+(Error|Exception):|P[0-9]{4}' | sort -u; exit 1; }
python scenario.py "$origin"
