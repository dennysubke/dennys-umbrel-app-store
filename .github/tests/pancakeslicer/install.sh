#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
docker pull zimengxiong/pancakeslicer:0.6.7@sha256:6908b52b274282f8dc02c6f6328c68b226ab2d2965c51268a4423ba3b679e37d
trap 'docker rm -fv pancake-probe >/dev/null' EXIT
docker run -d --name pancake-probe --user 65532:65532 --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:6953:6868 -e PANCAKE_URL=http://127.0.0.1:6868 -e ORCA_WEB_ALLOWED_HOSTS=umbrel.local zimengxiong/pancakeslicer:0.6.7@sha256:6908b52b274282f8dc02c6f6328c68b226ab2d2965c51268a4423ba3b679e37d
curl -fsS --retry 10 --retry-all-errors --retry-max-time 90 http://127.0.0.1:6953/healthz -o /dev/null
if docker exec pancake-probe /usr/bin/pancakeslicer status >/dev/null; then echo 'CLI status successful'; fi
python scenario.py
