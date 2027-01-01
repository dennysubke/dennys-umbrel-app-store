#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export DB_PASSWORD=$(openssl rand -hex 32)
docker run -d --name db --network library --user 70:70 --cap-drop ALL --security-opt no-new-privileges -e POSTGRES_PASSWORD -e DB_PASSWORD -e POSTGRES_DB=staaash -v "$PWD/init.sql:/docker-entrypoint-initdb.d/init.sql:ro" --tmpfs /var/lib/postgresql:uid=70,gid=70 --tmpfs /var/run/postgresql:uid=70,gid=70 postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for n in {1..60};do if docker exec db pg_isready -h 127.0.0.1 -U staaash -d staaash >/dev/null;then break;fi;sleep 1;done
origin=http://172.26.31.10:2113
mkdir "$RUNNER_TEMP/files";sudo chown 1000:1000 "$RUNNER_TEMP/files"
common=(--network library --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -v "$RUNNER_TEMP/files:/data/files" -e DB_PASSWORD -e NODE_ENV=production -e DB_USERNAME=staaash -e DB_DATABASE_NAME=staaash -e UPLOAD_LOCATION=/data/files)
img=ghcr.io/itsmeares/staaash:v2.3.1@sha256:81b885c0a0c0d502effbdab669619cd7a4a1ba07efcff3925ed9b7a0521670bd
docker run -d --name web --ip 172.26.31.10 "${common[@]}" -e PORT=2113 -e SECURE_COOKIES=false -e STAAASH_PUBLIC_URL="$origin" "$img"
for n in {1..90};do if curl -fs "$origin/api/health/live" >/dev/null;then break;fi;sleep 1;done
docker run -d --name worker "${common[@]}" "$img" node /worker/dist/index.js
python scenario.py "$origin"
