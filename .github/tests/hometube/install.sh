#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal cinema
image=ghcr.io/egalitarianmonkey/hometube:2.16.0@sha256:82b94bc3281853ee4f94fbb6789c286ab4b401973a0074d16375ed7fde2d3930
docker run -d --name footage --network cinema --cap-drop ALL "$image" sh -ec 'cd /tmp && ffmpeg -loglevel error -f lavfi -i testsrc2=size=640x360:rate=24 -f lavfi -i anullsrc=r=44100:cl=stereo -t 12 -c:v libx264 -preset ultrafast -c:a aac -movflags +faststart AlpineTrail.mp4 && exec python -m http.server 8000'
docker run -d --name cinema-app --network cinema --cap-drop ALL --security-opt no-new-privileges -e UI_LANGUAGE=en "$image" python -m streamlit run app/main.py --server.headless=true --server.address=0.0.0.0 --server.enableCORS=true --server.enableXsrfProtection=true
for attempt in {1..50}; do docker exec cinema-app wget -qO /dev/null http://127.0.0.1:8501/_stcore/health && docker exec cinema-app wget -qO /dev/null http://footage:8000/AlpineTrail.mp4 && break; sleep 1; done
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.cinema.IPAddress}}' cinema-app):8501"
