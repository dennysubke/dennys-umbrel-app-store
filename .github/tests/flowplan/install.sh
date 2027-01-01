#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python -m playwright install firefox
docker pull ghcr.io/yannicschuller/flowplan:0.17.1@sha256:664d03adf01c957785522bd529a290479deccacab56f91a766ae8c9fe0cc59e1
trap 'docker rm -fv flowplan-probe >/dev/null' EXIT
docker run -d --name flowplan-probe --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /app/data:uid=1000,gid=1000,mode=0700 -p 127.0.0.1:6954:3000 -e APP_URL=http://127.0.0.1:6954 ghcr.io/yannicschuller/flowplan:0.17.1@sha256:664d03adf01c957785522bd529a290479deccacab56f91a766ae8c9fe0cc59e1
curl -fsS --retry 12 --retry-all-errors --retry-max-time 120 http://127.0.0.1:6954/api/health -o /dev/null
python scenario.py
