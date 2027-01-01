#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal photos
run() { docker run -d --network photos --security-opt no-new-privileges "$@"; }
export DB_PASSWORD=$(openssl rand -hex 32)
export POSTGRES_PASSWORD="$DB_PASSWORD"
run --name db -e POSTGRES_PASSWORD -e POSTGRES_USER=immich -e POSTGRES_DB=immich -e POSTGRES_INITDB_ARGS=--data-checksums ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:41eacbe83eca995561fe43814fd4891e16e39632806253848efaf04d3c8a8b84
run --name redis valkey/valkey:8-bookworm@sha256:fea8b3e67b15729d4bb70589eb03367bab9ad1ee89c876f54327fc7c6e618571
run --name immich_server_1 -e DB_PASSWORD -e DB_USERNAME=immich -e DB_DATABASE_NAME=immich -e DB_HOSTNAME=db -e REDIS_HOSTNAME=redis -e IMMICH_MACHINE_LEARNING_ENABLED=false --restart on-failure:3 ghcr.io/immich-app/immich-server:v4.0.1@sha256:f77527b0defb6cb2a031913d654664096258383d80888cae77c15661b9593907
run --name swipe --user 101:101 --cap-drop ALL --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777 -v "$PWD/nginx.conf:/etc/nginx/nginx.conf:ro" --entrypoint nginx ghcr.io/dev-nick421/immich-swipe:v1.0@sha256:ef1a7fd2a4d595e9b89ed7b2b0d77d195f89fbdcf7ebcc73067c66d2242dbc8e -g 'daemon off;'
export SITE=http://$(docker inspect -f '{{.NetworkSettings.Networks.photos.IPAddress}}' swipe):8080
curl -fsS --retry 36 --retry-all-errors --retry-delay 4 "$SITE/api/server/ping" -o /dev/null
docker exec -i immich_server_1 node - < library.cjs | python scenario.py
