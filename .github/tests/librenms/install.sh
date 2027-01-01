#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
docker run --network none --user 1000:1000 --security-opt no-new-privileges --read-only --rm --entrypoint sh librenms/librenms:26.12.2@sha256:8be9c44610046c425789dd180e062d7962b7686ff106ac67c0e48949129e5760 -ec '
  id -u
  grep -E "^(CapEff|NoNewPrivs)" /proc/self/status
  getcap /usr/sbin/fping
  /usr/sbin/fping 127.0.0.1
' 2>&1 | python scenario.py
