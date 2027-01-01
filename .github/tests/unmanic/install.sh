#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8888
docker run -d --name web --network library --ip 172.26.31.10 --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /config:uid=1000,gid=1000 --tmpfs /library:uid=1000,gid=1000 --entrypoint /usr/bin/unmanic josh5/unmanic:0.4.1@sha256:36a705923193db6b8ca7abd5b57b81a7309d04aedd320ec0ef4e9ac5970be885
curl -fsS --retry 40 --retry-connrefused --retry-delay 1 "$origin/unmanic/api/v2/settings/libraries" -o /dev/null
python scenario.py "$origin"
