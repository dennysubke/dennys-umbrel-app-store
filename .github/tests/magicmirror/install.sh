#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8080
image=karsten13/magicmirror:v2.39.0@sha256:ff4cbaf7349860e74458f67e8f1fe3311e0d51fd26c7652ac5be109b51d82703
docker run --rm --network none --cap-drop ALL --user 1000:1000 --entrypoint node "$image" -p "process.cwd()+' '+require('./package.json').version"
mkdir "$RUNNER_TEMP/settings"; sudo chown 1000:1000 "$RUNNER_TEMP/settings"
docker run -d --name web --network library --ip 172.26.31.10 --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -v "$RUNNER_TEMP/settings:/settings" --tmpfs /tmp:mode=1777 -v "$PWD/setup.cjs:/run/setup.cjs:ro" -e MIRROR_ORIGIN="$origin" -e MM_CONFIG_FILE=/tmp/config.js --entrypoint sh "$image" -ec 'node /run/setup.cjs && exec node ./serveronly/index.mjs'
for mode in greeting world sky; do
 if [ "$mode" != greeting ]; then
  docker exec -i web node -e "require('fs').writeFileSync('/settings/modules.json',require('fs').readFileSync(0))" < "$mode.json"
  docker restart web
 fi
 for n in {1..50}; do
   if curl -fs "$origin/version" >/dev/null; then break; fi
   if [ "$(docker inspect -f '{{.State.Running}}' web)" != true ]; then docker logs web 2>&1 | grep -Ei 'error|cannot|denied' | cut -c1-140; exit 1; fi
   sleep 1
 done
 python scenario.py "$origin" "$mode"
done
