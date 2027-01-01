#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10
mkdir -p "$RUNNER_TEMP/blanksite"
docker run --rm --network none --cap-drop ALL --cap-add CHOWN --security-opt no-new-privileges -v "$RUNNER_TEMP/blanksite:/data" --entrypoint chown ghcr.io/jackpison/homebase-hub:1.90.2@sha256:11dfa3447ab9fb1589de441ee36a4c9a84d7d5bd5650b25c937c20bda2437c80 33:33 /data
docker run -d --name web --network library --ip 172.26.31.10 --user 33:33 --cap-drop ALL --security-opt no-new-privileges --tmpfs /var/www/html:uid=33,gid=33,mode=0755 --tmpfs /var/run/apache2:uid=33,gid=33 --tmpfs /var/lock/apache2:uid=33,gid=33 -v "$RUNNER_TEMP/blanksite:/var/www/html/site-data" --entrypoint /bin/sh ghcr.io/jackpison/homebase-hub:1.90.2@sha256:11dfa3447ab9fb1589de441ee36a4c9a84d7d5bd5650b25c937c20bda2437c80 -ec 'set -eu
cd /var/www/html
unzip -qn /usr/src/homebase-hub/site.zip
test -s index.php
test -w site-data
exec apache2-foreground'
for n in {1..45}; do
  if curl -fs "$origin/web/hub/core/assets/speculation-rules.json" -o /dev/null; then break; fi
  if [[ $(docker inspect -f '{{.State.Running}}' web) != true || $n = 45 ]]; then
    docker logs web 2>&1 | grep -Eo 'AH[0-9]+|Permission denied|Operation not permitted|cannot create|not found|Read-only file system' | sort -u
    exit 1
  fi
  sleep 1
done
python scenario.py "$origin"
