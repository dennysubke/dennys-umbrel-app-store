#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv "$RUNNER_TEMP/probe"
source "$RUNNER_TEMP/probe/bin/activate"
pip install --only-binary=:all: playwright==1.62.0
python browser.py
mkdir -p screens
docker network create --internal --subnet 10.245.80.0/24 ledger
run() { docker run -d --network ledger --security-opt no-new-privileges --cap-drop ALL "$@"; }
wait_ready() {
  for i in {1..100}; do
    if docker exec "$@" >/dev/null 2>&1; then return; fi
    [ "$(docker inspect -f '{{.State.Running}}' "$1")" = true ] || break
    sleep 2
  done
  echo "Not ready: $1"
  docker ps -a --format '{{.Names}} {{.Status}}'
  docker logs "$1" 2>&1 | grep -Eo 'EACCES|ECONNREFUSED|ENOTFOUND|[A-Z_]{4,} is required|permission denied|[A-Za-z]+Error|SQLSTATE [0-9]+|no such file or directory' | sort -u || true
  exit 1
}
for key in POSTGRES_PASSWORD APPLICATION_DB_PASSWORD APPLICATION_JWT_SECRET APP_SESSION_ID_SECRET BETTER_AUTH_SECRET; do
  export "$key=$(openssl rand -hex 32)"
done
caps=(--cap-add CHOWN --cap-add DAC_OVERRIDE --cap-add SETUID --cap-add SETGID)
run --name db "${caps[@]}" -e POSTGRES_PASSWORD -e APPLICATION_DB_PASSWORD -v "$PWD/db.sh:/docker-entrypoint-initdb.d/db.sh:ro" postgres:16@sha256:8c56a5f8982cf54400049fdfa1887ac6c3894f9a3c2e1c96646a69a7b9751084
run --name redis --user redis redis:7@sha256:19f8c410eb398a34e767a57c9fd37cb9fb6e8c7b34439db8e8b856d861c10669
run --name currency-rates-api -e DATABASE_URL='sqlite:/app/data/currency_rates.db?mode=rwc' -e HOST=0.0.0.0 -e PORT=8080 -e DEFAULT_API_BASE=USD -e SEED_ON_STARTUP=true -e SYNC_ON_STARTUP=false letehaha/currency-rates-api:v0.2.2@sha256:983fce3a65571a93749578176cf65e58695f81bb2f960c4ce7eeaa4632d7bf41
docker inspect -f '{{.Config.User}}' currency-rates-api
wait_ready db pg_isready -h 127.0.0.1 -U postgres
wait_ready redis redis-cli ping
wait_ready currency-rates-api wget -q --spider http://127.0.0.1:8080/health
export SITE=http://10.245.80.10:8080
run --name backend -e NODE_ENV=production -e IS_SELF_HOST=true -e SYSTEM_DEMO_DISABLED=true -e SYSTEM_MAX_SIGNUPS_ALLOWED=1 -e APPLICATION_PORT=8081 -e BETTER_AUTH_URL="$SITE" -e AUTH_ORIGIN="$SITE" -e BETTER_AUTH_COOKIE_PREFIX=denny_moneymatter -e APPLICATION_JWT_SECRET -e APP_SESSION_ID_SECRET -e BETTER_AUTH_SECRET -e APPLICATION_DB_PASSWORD -e APPLICATION_DB_USERNAME=ledger -e APPLICATION_DB_DATABASE=ledger -e APPLICATION_DB_HOST=db -e APPLICATION_DB_PORT=5432 -e APPLICATION_DB_DIALECT=postgres -e APPLICATION_REDIS_HOST=redis -e ATTACHMENTS_DIR=/app/packages/backend/data/attachments -e CURRENCY_RATES_API_URL=http://currency-rates-api:8080 -e DISABLE_BANK_LINKING=true letehaha/budget-tracker-be:v0.37.2@sha256:c0a9e02247295604738f197df4227393f6cc14767ea0f736c6f742d04a8636cc
wait_ready backend wget -q --spider http://127.0.0.1:8081/health
run --name frontend --ip 10.245.80.10 -e LISTEN_PORT=8080 -e IS_SELF_HOST=true -e DISABLE_BANK_LINKING=true -e SKIP_LANDING=true -e API_HTTP= -e BACKEND_URL=http://backend:8081 -e API_VER=/api/v1 -e MCP_BASE_URL= -e POSTHOG_KEY= -e POSTHOG_HOST= letehaha/budget-tracker-fe:v0.37.2@sha256:0cc3b1c9a5a8633b5047bd96df17efa4e018fb2dae9a3c74be47f3a37a07c631
wait_ready frontend wget -q --spider http://127.0.0.1:8080/
python scenario.py
