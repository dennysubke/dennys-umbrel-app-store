#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:8080
export pass=$(openssl rand -hex 18) SESSION_SECRET_KEY=$(openssl rand -hex 32)
export CREATE_SUPERUSER="admin@example.org:$pass"
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e CREATE_SUPERUSER -e SESSION_SECRET_KEY -e RUSTRAK_TELEMETRY=false -e PUBLIC_URL="$origin" rustrak/rustrak-server:v0.42.0@sha256:8579e9837c24c69b148f95675621aaf2a0ff676b4c2637c163166b10455654b3
curl -fsS --retry 30 --retry-connrefused --retry-delay 1 "$origin/health" -o /dev/null
python scenario.py "$origin"
