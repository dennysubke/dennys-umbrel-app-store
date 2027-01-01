#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:3210
export pass=$(openssl rand -hex 18) SECRET=$(openssl rand -hex 32)
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e SECRET -e MODE=private zavy86/wikidocs:2.0.9@sha256:ea90e73380fc7a18329749bc233f45b2ab4432268f5b2e4b0192276c64dcf60d
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/api/health" -o /dev/null
python scenario.py "$origin"
