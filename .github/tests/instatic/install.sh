#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:3001
export INSTATIC_SECRET_KEY="$(openssl rand -base64 32)"
docker run -d --name web --network library --ip 172.26.31.10 --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -e INSTATIC_SECRET_KEY -e PUBLIC_ORIGIN="$origin" -e DATABASE_URL=sqlite:/app/data/cms.db ghcr.io/corebunch/instatic:1.1.0@sha256:81465407347077e491500646bf0d7a2ef910dd638ed0b6167f44cf85fc3d3f29
unset INSTATIC_SECRET_KEY
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/health" -o /dev/null
python scenario.py "$origin"
