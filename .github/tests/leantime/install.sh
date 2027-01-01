#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal library
export MYSQL_PASSWORD="$(openssl rand -hex 24)" LEAN_SESSION_PASSWORD="$(openssl rand -hex 32)"
docker run -d --name db --network library --security-opt no-new-privileges -e MYSQL_RANDOM_ROOT_PASSWORD=yes -e MYSQL_PASSWORD -e MYSQL_USER=lean -e MYSQL_DATABASE=lean --log-driver none mysql:8.4@sha256:40cbe63f35f4ebcf8261d4bf3eceabce8a7d0043fef38b36315206a0c91a60ea
for i in {1..100}; do if docker exec db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u lean -h127.0.0.1 lean -e "SELECT 1"' >/dev/null 2>&1; then break; fi; sleep 1; done
export LEAN_DB_PASSWORD="$MYSQL_PASSWORD"
docker run -d --name web --network library --security-opt no-new-privileges -e LEAN_ALLOW_TELEMETRY=false -e LEAN_DB_HOST=db -e LEAN_DB_USER=lean -e LEAN_DB_DATABASE=lean -e LEAN_DB_PASSWORD -e LEAN_SESSION_PASSWORD leantime/leantime:3.19.1@sha256:c68d2bbaf41a0dd53eca9cb66019b89b72ad91b26c5a71706bcc24bb0f69633d
unset MYSQL_PASSWORD LEAN_DB_PASSWORD LEAN_SESSION_PASSWORD
origin=http://$(docker inspect -f '{{.NetworkSettings.Networks.library.IPAddress}}' web):8080
curl -fs --retry 30 --retry-connrefused --retry-delay 2 "$origin/install" >/dev/null
python scenario.py "$origin"
