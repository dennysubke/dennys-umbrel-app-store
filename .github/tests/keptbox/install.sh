#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
pip install --only-binary=:all: Pillow
origin=http://172.26.31.10:8080
docker run -d --name web --network library --ip 172.26.31.10 --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /data:uid=1000,gid=1000 --tmpfs /var/lib/keptbox:uid=1000,gid=1000 -e KEPT_ASK_DISK=false ghcr.io/keptbox/keptbox:0.10.10@sha256:329e054955cddc8faba7c985b8ef0e241b2abb8a252ca7c2fecfcc038c6567e1
curl -fsS --retry 40 --retry-connrefused --retry-delay 1 "$origin/api/v1/health" -o /dev/null
python scenario.py "$origin"
