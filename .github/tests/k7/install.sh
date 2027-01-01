#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
export K7_ADMIN_PASSWORD="Aa!2$(openssl rand -hex 21)"
export K7_DB_PASSWORD="$(openssl rand -hex 32)" POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export Database__Password="$K7_DB_PASSWORD" Security__ApiKeys__HashSecret="$(openssl rand -hex 32)"
trap 'docker rm -fv cine db >/dev/null; docker network rm screening >/dev/null' EXIT
docker network create --internal screening
mkdir -p movies
chmod 755 movies
docker run --rm --network none --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges -v "$PWD/movies:/work" --entrypoint ffmpeg ghcr.io/kaybi-gh/k7:1.21.1@sha256:1ce8e83b2b8804f77364d7745d213efc18f02361b4be5fef810e64fccf832082 -v error -f lavfi -i testsrc2=size=480x270:rate=24 -t 6 -an -c:v mpeg4 -q:v 3 -f mp4 '/work/Cloud Study (2025).mp4'
docker run -d --name db --network screening -v "$PWD/db.sh:/docker-entrypoint-initdb.d/db.sh:ro" --security-opt no-new-privileges -e POSTGRES_PASSWORD -e K7_DB_PASSWORD postgres:18-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5
for i in {1..45}; do docker exec db pg_isready -h 127.0.0.1 -U postgres >/dev/null && break; sleep 1; done
docker run -d --name cine --network screening --cap-drop ALL --cap-add CHOWN --cap-add SETUID --cap-add SETGID --cap-add DAC_OVERRIDE --security-opt no-new-privileges -v "$PWD/movies:/media/movies:ro" --tmpfs /data:mode=0755 -e Database__Provider=Postgres -e Database__Server=db -e Database__Name=K7 -e Database__UserID=k7 -e Database__Password -e Security__ApiKeys__HashSecret -e K7_ADMIN_USERNAME=admin -e K7_ADMIN_PASSWORD -e Security__ForceHttps=false -e Security__TrustPrivateProxies=false -e Paths__Config=/data/config -e Paths__Metadatas=/data/metadatas -e Paths__Logs=/data/logs -e Paths__Transcoding=/data/transcoding ghcr.io/kaybi-gh/k7:1.21.1@sha256:1ce8e83b2b8804f77364d7745d213efc18f02361b4be5fef810e64fccf832082
export BASE="http://$(docker inspect --format '{{.NetworkSettings.Networks.screening.IPAddress}}' cine):7080"
curl -fsS --retry 20 --retry-all-errors --retry-max-time 140 "$BASE/health" -o /dev/null
python scenario.py
