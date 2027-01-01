#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8788
export WEB_SYNC_PAIRING_SECRET=$(openssl rand -hex 32) WEB_E2EE_PASSPHRASE=$(openssl rand -hex 32)
export SYNC_PAIRING_SECRET="$WEB_SYNC_PAIRING_SECRET"
docker run -d --name sync --network library --ip 172.26.31.11 --security-opt no-new-privileges -e SYNC_PAIRING_SECRET ghcr.io/makrron/pomodorum-sync-server:0.4.4@sha256:a33d573a2bd1c225309cd5eca1cf4451f31b937c880108a94476c7de397ad2c7
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 http://172.26.31.11:8787/health -o /dev/null
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e WEB_SYNC_PAIRING_SECRET -e WEB_E2EE_PASSPHRASE -e WEB_SYNC_SERVER_URL=http://sync:8787 ghcr.io/makrron/pomodorum-web:0.4.4@sha256:45ff46224b1e32048466c98da04da2dee7bc26e5f97b493bf8d81ca70aba0595
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/api/v1/health" -o /dev/null
python scenario.py "$origin"
