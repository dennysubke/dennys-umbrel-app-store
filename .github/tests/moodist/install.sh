#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
image=ghcr.io/remvze/moodist:v3.1.1@sha256:44367c9ca0f1ec93a28dd3715ad39fa8e69e25cb64931ab655f86954c2ee4b93
docker pull "$image"
docker run -d --name moodist --user 1000:1000 --cap-drop=ALL --security-opt=no-new-privileges --read-only --tmpfs /config:uid=1000,gid=1000,size=8m --tmpfs /data:uid=1000,gid=1000,size=8m -p 127.0.0.1:6729:8080 "$image"
for attempt in {1..30}; do
  if curl -fs --max-time 2 http://127.0.0.1:6729/ -o /dev/null; then break; fi
  if [[ $(docker inspect -f '{{.State.Running}}' moodist) != true || $attempt == 30 ]]; then
    docker logs moodist 2>&1 | grep -Ei 'error|permission|denied|fatal' | cut -c1-140 || true
    exit 1
  fi
  sleep 1
done
python scenario.py
