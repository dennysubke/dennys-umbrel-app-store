#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens config
cat > config/overlook.yaml <<'YAML'
apps:
- check: Photos
  description: Family albums
  icon: immich.svg
  name: Photos
  url: https://immich.example.test
- check: Library
  description: Bedtime stories
  icon: audiobookshelf.svg
  name: Library
  url: https://audiobookshelf.example.test
- check: Cinema
  description: Movie nights
  icon: jellyfin.svg
  name: Cinema
  url: https://jellyfin.example.test
- check: Documents
  description: Receipts and records
  icon: paperless-ngx.svg
  name: Documents
  url: https://paperless-ngx.example.test
- check: Files
  description: Shared projects
  icon: nextcloud.svg
  name: Files
  url: https://nextcloud.example.test
- check: Music
  description: Record collection
  icon: plex.svg
  name: Music
  url: https://plex.example.test
- check: Code
  description: Private repositories
  icon: forgejo.svg
  name: Code
  url: https://forgejo.example.test
- check: Calendar
  description: Family plans
  icon: radicale.svg
  name: Calendar
  url: https://radicale.example.test
- check: Lights
  description: House controls
  icon: home-assistant.svg
  name: Lights
  url: https://home-assistant.example.test
sources:
  gatus:
  - areas:
      Archive: storage
      Edge: network
      Lab: servers
      Library: apps
    threshold: 1
    url: http://gatus:8080
tools:
- icon: gatus.svg
  name: Gatus
  url: https://status.example.test
YAML
cat > config/config.yaml <<'YAML'
endpoints:
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Photos
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Library
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Cinema
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Documents
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Files
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Music
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Code
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Calendar
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Library
  interval: 5s
  name: Lights
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Archive
  interval: 5s
  name: Archive mirror
  url: http://dashboard:8081/
- conditions:
  - '[STATUS] == 200'
  group: Archive
  interval: 5s
  name: Disk pool
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Edge
  interval: 5s
  name: Gateway
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Edge
  interval: 5s
  name: Resolver
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Lab
  interval: 5s
  name: Workshop
  url: http://dashboard:8080/
- conditions:
  - '[STATUS] == 200'
  group: Lab
  interval: 5s
  name: Studio
  url: http://dashboard:8080/
YAML
docker network create --internal observations
docker volume create utilities
docker run --rm --network none --read-only --cap-drop ALL -v utilities:/tools busybox:1.37.0-musl@sha256:ab3c17bffe320906cb217e1ef8d840a2c188a4a133b53216f6f10acb6360981d cp /bin/busybox /tools/busybox
docker run -d --name dashboard --network observations --read-only --cap-drop ALL -v utilities:/tools:ro -v "$PWD/config:/etc/overlook:ro" ghcr.io/bnlqn/overlook:0.9.0@sha256:05eb5814fc977cb3ac40559445e23085223f5ff82487ed79c9bdf9ad51d446e7
docker run -d --name gatus --network observations -v "$PWD/config:/config:ro" ghcr.io/twin/gatus:v5.38.0@sha256:085ed63da963728965d00a3c78aa6167e3bf135218485b893201758e079e8415
docker exec dashboard /tools/busybox wget -q -O /dev/null http://127.0.0.1:8080/snapshot
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.observations.IPAddress}}' dashboard):8080"
