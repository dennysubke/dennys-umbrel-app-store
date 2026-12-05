#!/bin/sh
set -eu
valkey-server --cluster-enabled yes --cluster-config-file /data/nodes.conf \
  --cluster-announce-hostname valkey --cluster-preferred-endpoint-type hostname \
  --appendonly yes &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true' TERM INT
until valkey-cli ping >/dev/null 2>&1; do kill -0 "$pid"; sleep 1; done
if valkey-cli cluster info | grep -q '^cluster_slots_assigned:0'; then
  valkey-cli cluster addslotsrange 0 16383
fi
wait "$pid"
