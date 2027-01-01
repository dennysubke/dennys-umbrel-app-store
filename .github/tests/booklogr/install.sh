#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir -p client instance
docker network create --internal reader-net
export SITE=http://127.0.0.1:6845
export BOOKLOGR_PASSWORD=$(openssl rand -hex 24) AUTH_SECRET_KEY=$(openssl rand -hex 32)
web=mozzo/booklogr-web:v1.12.0@sha256:e795ff9ddfc0d1900bb9f15e5c82f6a6f8f84c922faa4575d3f6df2e536664b3
api=mozzo/booklogr:v1.12.0@sha256:f442678f8a8084488ffdb519d3ff9e33446bb16072735b5d4f6fde30369b6df1
docker pull "$web"
docker pull "$api"
safe=(--cap-drop=ALL --security-opt=no-new-privileges --read-only --user "$(id -u):$(id -g)")

docker run -d --name reader "${safe[@]}" --network reader-net -e BOOKLOGR_PASSWORD -e AUTH_SECRET_KEY -e AUTH_ALLOW_REGISTRATION=false -e EXPORT_FOLDER=/app/instance/exports -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD/client:/client:ro" -v "$PWD/instance:/app/instance" -v "$PWD/reader.py:/app/reader.py:ro" -v "$PWD/start.sh:/start.sh:ro" --tmpfs /tmp:size=32m --entrypoint /bin/sh "$api" /start.sh
for i in {1..60}; do
 if docker exec reader python -c 'import urllib.request;import socket; socket.create_connection(("127.0.0.1",5000),1).close()' 2>/dev/null; then break; fi
 if [[ $(docker inspect -f '{{.State.Running}}' reader) != true || $i == 60 ]]; then
   docker logs reader 2>&1 | grep -Ei 'Error:|permission denied|not found|read-only' | cut -c1-105 | tail -6 || true
   exit 1
 fi
 sleep 1
done
export TARGET=$(docker inspect -f '{{(index .NetworkSettings.Networks "reader-net").IPAddress}}' reader)
export SITE="http://$TARGET:5000"
docker run --rm "${safe[@]}" --network none -v "$PWD/client:/client" -v "$PWD/client.sh:/client.sh:ro" -e SITE --entrypoint /bin/sh "$web" /client.sh
python scenario.py
