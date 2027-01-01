#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export POSTGRES_PASSWORD="$(openssl rand -hex 20)" ENCRYPTION_KEY="$(openssl rand -hex 32)" BETTER_AUTH_SECRET="$(openssl rand -hex 32)"
docker run -d --name db --network library --security-opt no-new-privileges -e POSTGRES_PASSWORD -e POSTGRES_USER=riffado -e POSTGRES_DB=riffado postgres:16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93
for i in {1..60}; do if docker exec db pg_isready -h 127.0.0.1 -U riffado; then break; fi; sleep 1; done
export DATABASE_URL="postgresql://riffado:${POSTGRES_PASSWORD}@db:5432/riffado" APP_URL=http://172.26.31.10:3000
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e DATABASE_URL -e ENCRYPTION_KEY -e BETTER_AUTH_SECRET -e APP_URL -e HOSTNAME=0.0.0.0 -e DEFAULT_STORAGE_TYPE=local -e LOCAL_STORAGE_PATH=/app/audio -v audio:/app/audio ghcr.io/riffado/riffado:0.7.1@sha256:4bb9a7394515e9ce251bac703834dfe62825b42487186cb582d79e4f10eb5132
unset POSTGRES_PASSWORD ENCRYPTION_KEY BETTER_AUTH_SECRET DATABASE_URL
curl -fs --retry 55 --retry-connrefused --retry-delay 2 "$APP_URL/api/health" >/dev/null
python scenario.py "$APP_URL"
