#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
export BICHON_ENCRYPT_PASSWORD="$(openssl rand -hex 32)"
trap 'docker rm -fv bichon-test >/dev/null' EXIT
docker run -d --name bichon-test --user 1000:1000 --security-opt no-new-privileges --cap-drop ALL --tmpfs /data:mode=0700,uid=1000,gid=1000 -p 127.0.0.1:6956:15630 -e BICHON_ROOT_DIR=/data -e BICHON_ENCRYPT_PASSWORD rustmailer/bichon:2.5.0@sha256:b2c6dbba816d473f0be05dc7ad4804b7186e2f90274f9a8683395ae1bd02fa26
curl -fsS --retry 15 --retry-all-errors --retry-max-time 120 http://127.0.0.1:6956/api/status -o /dev/null
python scenario.py
