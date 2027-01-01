#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export POSTGRES_PASSWORD BETTER_AUTH_SECRET DS_SECRET_KEY DATABASE_URL
POSTGRES_PASSWORD=$(openssl rand -hex 24)
BETTER_AUTH_SECRET=$(openssl rand -hex 32)
DS_SECRET_KEY=$(openssl rand -base64 32)
DATABASE_URL="postgresql://dory:${POSTGRES_PASSWORD}@postgres:5432/dory"
opts=(--network library --cap-drop ALL --security-opt no-new-privileges)
docker run -d --name postgres "${opts[@]}" --user 999:999 --tmpfs /var/lib/postgresql/data:uid=999,gid=999,mode=0700 -e POSTGRES_PASSWORD -e POSTGRES_USER=dory -e POSTGRES_DB=dory postgres:17.12-bookworm@sha256:b05ed042e6779f57c6a9b67eb475035c254a7ac8b6dfb1280491aa5bd83da3b8
for n in {1..60};do docker exec postgres pg_isready -h 127.0.0.1 -U dory && break; sleep 1;done
docker run -d --name web "${opts[@]}" --ip 172.26.31.10 --user 1000:1000 --tmpfs /app/localdata:uid=1000,gid=1000,mode=0700 -e DATABASE_URL -e BETTER_AUTH_SECRET -e DS_SECRET_KEY -e DORY_RUNTIME=docker -e NEXT_PUBLIC_DORY_RUNTIME=docker -e DORY_APPS_ENABLED=false -e DORY_LOCAL_FILES_STORAGE_DIR=/app/localdata/local-files -e DB_TYPE=postgres -e BETTER_AUTH_URL=http://localhost:6963 -e TRUSTED_ORIGINS=http://localhost:6963 dorylab/dory:v0.47.2@sha256:e7fe5ff1d6c071cf12681c212ea9fb957e13f0457876d7ca307ba9c9ea14ec8f
for n in {1..100}; do
  curl -fs http://172.26.31.10:3000/sign-in -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' web) != true ]];then
    docker logs web 2>&1 | grep -Eo 'P[0-9]{4}|EACCES|EPERM|ECONNREFUSED|ENOTFOUND|Missing required environment variables|Migration failed|ERR_[A-Z_]+' | sort -u || :
    exit 1
  fi
  sleep 1
done
curl -fsS http://172.26.31.10:3000/sign-in -o /dev/null
python -u scenario.py
