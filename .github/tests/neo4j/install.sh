#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export NEO4J_AUTH FIXTURE
FIXTURE=$(openssl rand -hex 24)
NEO4J_AUTH="neo4j/$FIXTURE"
opts=(--network library --cap-drop ALL --security-opt no-new-privileges)
docker run -d --name graph "${opts[@]}" --user 7474:7474 --tmpfs /data:uid=7474,gid=7474,mode=0700 --tmpfs /logs:uid=7474,gid=7474,mode=0700 -e NEO4J_AUTH -e NEO4J_server_memory_heap_initial__size=256m -e NEO4J_server_memory_heap_max__size=512m -e NEO4J_server_memory_pagecache_size=256m -e NEO4J_server_bolt_advertised__address=localhost:6963 neo4j:2026.11.0-community@sha256:cc4a557fe6ca37e102b27f2955cacc761d5eb7429d1c7d44da85f3cf28f80fea
docker run -d --name web "${opts[@]}" --ip 172.26.31.10 --user 101:101 -v "$PWD/gateway.conf:/etc/nginx/nginx.conf:ro" --entrypoint nginx nginx:1.30.9-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce -g 'daemon off;'
docker exec web nginx -t
for n in {1..60}; do
  if [[ $(docker inspect -f '{{.State.Running}}' web) != true ]];then echo 'Gateway stopped';exit 1;fi
  curl --connect-timeout 2 --max-time 4 -fs http://172.26.31.10:8080/browser/ -o /dev/null && break
  if [[ $(docker inspect -f '{{.State.Running}}' graph) != true ]];then
    docker logs graph 2>&1 | grep -Eo 'Permission denied|Invalid setting|Unrecognized setting|OutOfMemoryError|[a-zA-Z]+Exception' | sort -u || :
    exit 1
  fi
  sleep 2
done
curl --connect-timeout 2 --max-time 4 -fsS http://172.26.31.10:8080/browser/ -o /dev/null
echo 'Gateway ready'
python -u scenario.py
