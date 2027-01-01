#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export POSTGRES_PASSWORD SESSION_SECRET CRON_SECRET DATABASE_URL
POSTGRES_PASSWORD=$(openssl rand -hex 24)
SESSION_SECRET=$(openssl rand -hex 32)
CRON_SECRET=$(openssl rand -hex 32)
DATABASE_URL="postgresql://smartflow:$POSTGRES_PASSWORD@postgres:5432/smartflow"
opts=(--network library --cap-drop ALL --security-opt no-new-privileges)
docker run -d --name postgres "${opts[@]}" --user 999:999 --tmpfs /var/lib/postgresql/data:uid=999,gid=999,mode=0700 -e POSTGRES_PASSWORD -e POSTGRES_DB=smartflow -e POSTGRES_USER=smartflow postgres:17.12-bookworm@sha256:b05ed042e6779f57c6a9b67eb475035c254a7ac8b6dfb1280491aa5bd83da3b8
docker run -d --name redis "${opts[@]}" --user 999:999 --tmpfs /data:uid=999,gid=999,mode=0700 redis:7.4.12-alpine@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe redis-server --appendonly yes
for n in {1..60};do docker exec postgres pg_isready -h 127.0.0.1 -U smartflow && break; sleep 1;done
docker run -d --name web --ip 172.26.31.10 "${opts[@]}" --user 1000:1000 -e SESSION_SECRET -e CRON_SECRET -e DATABASE_URL -e REDIS_URL=redis://redis:6379 -e NODE_ENV=production -e SFS_DEPLOYMENT_MODE=self_hosted -e APP_URL=http://localhost:6962 ghcr.io/smartflowsocial/smartflowsocial:v1.1.0@sha256:8f070f6530f986ddd76f7eb9b94e17404ce3cf5602b6a187a6b1a1db9a7f8fdb
for n in {1..100}; do
  curl -fs http://172.26.31.10:3000/healthcheck -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' web) != true ]];then
    docker logs web 2>&1 | grep -Eo 'P[0-9]{4}|EACCES|EPERM|ECONNREFUSED|ENOTFOUND|Missing required environment variables|Migration failed|ERR_[A-Z_]+' | sort -u || :
    exit 1
  fi
  sleep 1
done
curl -fsS http://172.26.31.10:3000/healthcheck -o /dev/null
python -u scenario.py
