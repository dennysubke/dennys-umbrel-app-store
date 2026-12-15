#!/usr/bin/env bash
set -euo pipefail
umask 077
case "$NETWORK_NAME" in
  mainnet) chain=main; pool_network=bitcoin ;;
  regtest) chain=regtest; pool_network=regtest ;;
  *) echo "Select Bitcoin mainnet and restart Miningpool Observer." >&2; exec sleep infinity ;;
esac
export CONFIG_FILE=/tmp/daemon.toml
# jq's JSON strings escape quotes, backslashes and control characters for TOML.
# This upstream revision spells the deserialized field "pool_identificatoin".
jq -nr --arg network "$pool_network" '
  "database_url = \"postgresql://observer:\(env.PGPASSWORD)@db:5432/observations\"",
  "log_level = \"info\"",
  "rpc_host = \(env.RPC_HOST|tojson)",
  "rpc_port = \(env.RPC_PORT|tonumber)",
  "rpc_user = \(env.RPC_USER|tojson)",
  "rpc_password = \(env.RPC_PASSWORD|tojson)",
  "retag_transactions = false",
  "[pool_identificatoin]",
  "network = \($network|tojson)",
  "[prometheus]",
  "enable = true",
  "address = \"127.0.0.1:23842\""
' > "$CONFIG_FILE"
# Do not run costly UTXO scans during initial sync. Verify the actual network.
until curl --silent --fail --max-time 15 --user "$RPC_USER:$RPC_PASSWORD" \
  -H 'Content-Type: application/json' --data '{"id":1,"method":"getblockchaininfo","params":[]}' \
  "http://$RPC_HOST:$RPC_PORT/" | jq -e --arg chain "$chain" \
  '.result.chain == $chain and .result.initialblockdownload == false' >/dev/null; do
  echo "Waiting for a synchronized Bitcoin node on $NETWORK_NAME."
  sleep 30
done
unset RPC_PASSWORD RPC_USER PGPASSWORD
exec /app/daemon
