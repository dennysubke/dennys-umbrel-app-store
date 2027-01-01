#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export NODEBB_ADMIN_PASSWORD="$(openssl rand -hex 18)" NODEBB_DB_PASSWORD="$(openssl rand -hex 32)" NODEBB_URL=http://172.26.31.10:4567
docker run -d --name db --network library --security-opt no-new-privileges -e NODEBB_DB_PASSWORD redis:8.12.2-alpine@sha256:7c001f908c1ff6b7cb87fabf75dce17abea4de0f4a4a1e26d94a43a7c2a4ddb2 sh -ec 'printf "requirepass %s\nappendonly yes\n" "$NODEBB_DB_PASSWORD" | exec redis-server -'
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e NODEBB_DB_PASSWORD -e NODEBB_ADMIN_PASSWORD -e NODEBB_URL -e NODEBB_PORT=4567 -e NODEBB_ADMIN_USERNAME=admin -e NODEBB_ADMIN_EMAIL=admin@example.org -e NODEBB_DB=redis -e NODEBB_DB_HOST=db -e NODEBB_DB_PORT=6379 -e NODEBB_DB_NAME=0 -v "$PWD/start.sh:/opt/start.sh:ro" --entrypoint tini ghcr.io/nodebb/nodebb:4.17.4@sha256:4596011d8e2ad7126e1636f0372768c51c3a8c0a5564070d1e51e4982e4d502f -- sh /opt/start.sh
unset NODEBB_DB_PASSWORD
for i in {1..145}; do
  if curl -fs "$NODEBB_URL/api/config" >/dev/null; then python scenario.py "$NODEBB_URL"; exit; fi
  if test "$(docker inspect -f '{{.State.Running}}' web)" != true; then break; fi
  sleep 2
done
docker logs web 2>&1 | grep -Eo 'Preparing the forum|Compiling forum assets|EACCES|MODULE_NOT_FOUND|ENOENT|ECONNREFUSED|ERR_[A-Z_]+' | sort -u
exit 1
