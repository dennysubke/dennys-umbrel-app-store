#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal library
docker run -d --name feeds --network library --security-opt no-new-privileges rssbridge/rss-bridge:2026-12-19@sha256:ec70ae2da66236338ca5b91c194e0f8b65826de25541306a3d6a760d6eb41c72
url="http://$(docker inspect -f '{{.NetworkSettings.Networks.library.IPAddress}}' feeds)"
curl -fsS --retry 20 --retry-connrefused --retry-delay 1 -o /dev/null "$url/"
python scenario.py "$url"
