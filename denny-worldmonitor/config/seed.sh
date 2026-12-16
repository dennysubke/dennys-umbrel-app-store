#!/bin/sh
# Use the upstream image's Node programs. Bound slow providers and avoid overlapping runs.
set -eu
cd /app
child=
stop() {
  if [ -n "$child" ]; then
    kill -TERM "$child" 2>/dev/null || true
    wait "$child" 2>/dev/null || true
  fi
  exit 0
}
trap stop TERM INT

refresh() {
  echo "Refreshing $1"
  # Do not log provider URLs, response bodies or credentials.
  timeout -k 10 150 node "scripts/seed-$1.mjs" >/dev/null 2>&1 &
  child=$!
  if wait "$child"; then
    echo "Finished $1"
  else
    echo "Could not refresh $1 (status $?). Will retry on the next pass." >&2
  fi
  child=
}

while :; do
  start=$(date +%s)
  # Load the visible map before longer regional and economic imports.
  for source in earthquakes natural-events weather-alerts crypto-quotes market-quotes; do
    refresh "$source"
  done
  if [ "${SEED_PROFILE:-home}" = full ]; then
    # The upstream loop also accepts UPSTASH_REDIS_REST_TOKEN directly.
    exec /app/seeders-loop.sh
  fi
  for source in commodity-quotes climate-news climate-anomalies aviation economic-calendar fear-greed disease-outbreaks; do
    refresh "$source"
  done
  if [ -n "${NASA_FIRMS_API_KEY:-}" ]; then refresh fire-detections; fi
  if [ -n "${FRED_API_KEY:-}" ]; then refresh fred-rates; fi
  if [ -n "${EIA_API_KEY:-}" ]; then refresh eia-petroleum; fi
  if [ -n "${CLOUDFLARE_API_TOKEN:-}" ]; then refresh internet-outages; fi
  remaining=$(( start + SEED_INTERVAL_SECONDS - $(date +%s) ))
  if [ "$remaining" -gt 0 ]; then
    sleep "$remaining" &
    child=$!
    wait "$child"
    child=
  fi
done
