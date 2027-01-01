#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens config data
sudo chown 1000:1000 config data
docker network create --internal archive
export MEDIARIUM_ADMIN_PASSWORD="Q7!x$(openssl rand -hex 21)"
docker run -d --name catalog --network archive --security-opt no-new-privileges --cap-drop ALL --user 1000:1000 --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777 -v "$PWD/config:/config" -v "$PWD/data:/data" -e MEDIARIUM_ADMIN_PASSWORD -e TRUSTED_PROXIES=127.0.0.1 -e DOWNLOADS_DIR=/data/downloads -e MOVIES_DIR=/data/movies -e TV_DIR=/data/tv -e MUSIC_DIR=/data/music -e EBOOKS_DIR=/data/ebooks -e AUDIOBOOKS_DIR=/data/audiobooks -e OTHER_DIR=/data/other -e MEDIARIUM_DISABLE_STATS=1 -e MEDIARIUM_ADMIN_USERNAME=curator -e TZ=Etc/UTC -e CONFIG_DIR=/config --entrypoint /sbin/tini ghcr.io/rdborg/mediarium:4.2.3@sha256:d5289da0c20cad104afeca79da5792ea2ad7d854bf1d592db0727fd9c308b296 -- /app/app
export SITE=http://$(docker inspect -f '{{.NetworkSettings.Networks.archive.IPAddress}}' catalog):8264
curl --retry 20 --retry-all-errors --retry-delay 2 -fsS "$SITE/api/version" -o /dev/null
python scenario.py
