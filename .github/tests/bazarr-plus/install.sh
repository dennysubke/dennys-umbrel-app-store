#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
origin=http://172.26.31.10:6767
docker run -d --name web --network library --ip 172.26.31.10 --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --tmpfs /config:uid=1000,gid=1000 --tmpfs /media:uid=1000,gid=1000 -e HOME=/config ghcr.io/lavx/bazarr:2.8.3@sha256:073b3fa13d47a45cb3a340f559d88efa0f448fb74977d09af9d44908fba7c0d3
for n in {1..100}; do
 if curl -fs "$origin/" -o /dev/null && curl -fs "$origin/_supervisor/status" | grep -q '"running"';then break;fi
 sleep 1
done
for title in 'Paper Lantern (2024)' 'Moss Garden (2025)' 'Last Tram (2026)'; do
  docker exec web ffmpeg -loglevel error -f lavfi -i color=c=blue:s=320x240:d=3 -c:v mpeg4 "/media/$title.mkv"
  docker exec web sh -c 'printf "1\n00:00:00,000 --> 00:00:02,000\nThe lights are on.\n" > "$1"' sh "/media/$title.en.srt"
done
python scenario.py "$origin"
