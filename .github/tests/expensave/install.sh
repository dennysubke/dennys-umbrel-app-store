#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal budget
export MARIADB_PASSWORD=$(openssl rand -hex 32)
export DATABASE_PASS="$MARIADB_PASSWORD"
export MARIADB_ROOT_PASSWORD=$(openssl rand -hex 32)
export JWT_PASSPHRASE=$(openssl rand -hex 32)
export APP_SECRET=$(openssl rand -hex 32)
docker run -d --name database --network budget -e MARIADB_DATABASE=expensave -e MARIADB_USER=expensave -e MARIADB_PASSWORD -e MARIADB_ROOT_PASSWORD mariadb:11@sha256:2b25eed044d8a905fc485627cd479a424b44561ae5f5a39b63cc3e89edbb20d8
for attempt in {1..60}; do docker exec database healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break; sleep 2; done
docker run -d --name finance --network budget --security-opt no-new-privileges -e DATABASE_PASS -e DATABASE_HOST=database -e DATABASE_USER=expensave -e DATABASE_NAME=expensave -e JWT_PASSPHRASE -e APP_SECRET -e LOCALE=en -e TZ=UTC algirdasc/expensave:v1.2.0@sha256:c1c188be51b8b020c665c5cb269734229b8a9ef80465de01f4ed5a84d364a655
for attempt in {1..90}; do docker exec finance curl -fsS http://localhost:18000/ui/config.json >/dev/null 2>&1 && break; sleep 2; done
python scenario.py "http://$(docker inspect -f '{{.NetworkSettings.Networks.budget.IPAddress}}' finance):18000"
