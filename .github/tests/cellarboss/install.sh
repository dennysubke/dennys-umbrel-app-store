#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir screens
docker network create --internal --subnet=172.26.31.0/24 library
export FIRST_ADMIN="$(openssl rand -hex 18)" BETTER_AUTH_SECRET="$(openssl rand -hex 32)"
origin=http://172.26.31.10:3000
docker run -d --name backend --network library --security-opt no-new-privileges -e DATABASE_TYPE=sqlite -e DATABASE_URL=/config/cellarboss.sqlite -e UPLOAD_DIR=/uploads -e CORS="$origin" -e BETTER_AUTH_URL="$origin" -e BETTER_AUTH_SECRET -e FIRST_ADMIN -v cellar:/config -v labels:/uploads -v "$PWD/owner.mjs:/app/dist/src/seeds/000_admin_user.js:ro" ghcr.io/cellarboss/cellarboss-backend:0.10.6@sha256:4dbb9f371f49d311fede01fd6907aa95c7db3a766b71579a2523dd9a4a737141
docker run -d --name web --network library --ip 172.26.31.10 --security-opt no-new-privileges -e CELLARBOSS_SERVER=http://backend:5000 -e BETTER_AUTH_URL=http://backend:5000 -e BETTER_AUTH_SECRET ghcr.io/cellarboss/cellarboss-web:0.10.6@sha256:e51f3d071b7a11de96d81e368121e17940bc25134286bbf823a4b0b41bc2c239
unset BETTER_AUTH_SECRET
ready() {
  for i in {1..90}; do
    if docker exec backend node -e 'require("net").connect(5000,"127.0.0.1",()=>process.exit(0))' 2>/dev/null && curl -fs "$origin/login" >/dev/null; then return; fi
    sleep 1
  done
  docker ps -a --format '{{.Names}} {{.Status}}'
  exit 1
}
ready
python scenario.py "$origin" create
docker restart backend web
ready
python scenario.py "$origin" check
