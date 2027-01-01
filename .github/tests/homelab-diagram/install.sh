#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
docker pull ghcr.io/goblinmine/homelab-diagram:0.7.0@sha256:567d7fd50a23581efdb3d3685e71c9b327e326ed2028acad98f0c10384f89078
trap 'docker rm -fv diagram-probe >/dev/null' EXIT
docker run -d --name diagram-probe --user 1654:1654 --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:6952:8080 ghcr.io/goblinmine/homelab-diagram:0.7.0@sha256:567d7fd50a23581efdb3d3685e71c9b327e326ed2028acad98f0c10384f89078
curl -fsS --retry 10 --retry-all-errors --retry-max-time 90 http://127.0.0.1:6952/ -o /dev/null
python scenario.py
