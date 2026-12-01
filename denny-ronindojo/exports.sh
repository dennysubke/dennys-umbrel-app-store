# Capture only the active LAN interface's display fields. Route lookup is local.
_denny_ronindojo_lan_details() {
  local route iface address wireless
  route="$(ip -j -4 route get 192.0.2.1 2>/dev/null)" || return 0
  iface="$(jq -er '.[0].dev // empty' <<< "${route}")" || return 0
  address="$(jq -er '.[0].prefsrc // .[0].src // empty' <<< "${route}")" || return 0
  [[ "${iface}" =~ ^[[:alnum:]_.:-]+$ ]] || return 0
  wireless=false
  if [[ -d "/sys/class/net/${iface}/wireless" ]]; then wireless=true; fi
  ip -j -4 address show dev "${iface}" 2>/dev/null |
    jq -ce --arg address "${address}" --argjson wifi "${wireless}" '
      .[0] | (.addr_info[] | select(.local == $address)) as $ipv4 |
      {address: $address, interface: .ifname, prefix: $ipv4.prefixlen,
       type: (if $wifi then "Wi-Fi" elif .link_type == "ether" then "Ethernet" else .link_type end),
       mac: .address}' || true
}
export APP_DENNY_RONINDOJO_LAN_DETAILS="$(_denny_ronindojo_lan_details)"
export APP_DENNY_RONINDOJO_LAN_IPV4="$(jq -r '.address // empty' <<< "${APP_DENNY_RONINDOJO_LAN_DETAILS}" 2>/dev/null || true)"
unset -f _denny_ronindojo_lan_details

# Provider exports are loaded by Umbrel for this app's transitive dependencies.
# Core's generic names take precedence if both Core and Knots are active. An
# explicit Knots selection must use its namespaced values in that situation.
_ronin_bitcoin_choice=""
if [[ -f "${EXPORTS_APP_DIR}/settings.yml" ]]; then
  _ronin_bitcoin_choice="$(yq e '.dependencies.bitcoin // ""' "${EXPORTS_APP_DIR}/settings.yml")"
fi
_ronin_bitcoin_prefix=APP_BITCOIN
APP_DENNY_RONINDOJO_BITCOIN_APP_ID=bitcoin
if [[ "$_ronin_bitcoin_choice" == bitcoin-knots ]] ||
   [[ -z "$_ronin_bitcoin_choice" && -n "${APP_BITCOIN_KNOTS_NODE_IP:-}" && "${APP_BITCOIN_NODE_IP:-}" == "$APP_BITCOIN_KNOTS_NODE_IP" ]]; then
  _ronin_bitcoin_prefix=APP_BITCOIN_KNOTS
  APP_DENNY_RONINDOJO_BITCOIN_APP_ID=bitcoin-knots
fi
export APP_DENNY_RONINDOJO_BITCOIN_APP_ID
for _ronin_field in NODE_IP RPC_PORT RPC_USER RPC_PASS ZMQ_RAWTX_PORT ZMQ_HASHBLOCK_PORT NETWORK; do
  _ronin_var="${_ronin_bitcoin_prefix}_${_ronin_field}"
  export "APP_DENNY_RONINDOJO_BITCOIN_${_ronin_field}=${!_ronin_var:-}"
done
unset _ronin_field _ronin_var _ronin_bitcoin_prefix _ronin_bitcoin_choice

case "${APP_DENNY_RONINDOJO_BITCOIN_NETWORK}" in
  mainnet) APP_DENNY_RONINDOJO_CHAIN=mainnet; APP_DENNY_RONINDOJO_NETWORK=mainnet ;;
  testnet|testnet4|signet)
    APP_DENNY_RONINDOJO_CHAIN="${APP_DENNY_RONINDOJO_BITCOIN_NETWORK}"
    APP_DENNY_RONINDOJO_NETWORK=testnet ;;
  *) APP_DENNY_RONINDOJO_CHAIN=unsupported; APP_DENNY_RONINDOJO_NETWORK=unsupported ;;
esac
export APP_DENNY_RONINDOJO_CHAIN APP_DENNY_RONINDOJO_NETWORK

if [[ -n "${APP_FULCRUM_NODE_IP:-}" && "${APP_ELECTRS_NODE_IP:-}" == "$APP_FULCRUM_NODE_IP" ]]; then
  APP_DENNY_RONINDOJO_BATCH_SUPPORT=active
  APP_DENNY_RONINDOJO_ELECTRUM_ONION="${APP_FULCRUM_RPC_HIDDEN_SERVICE:-}"
else
  APP_DENNY_RONINDOJO_BATCH_SUPPORT=inactive
  APP_DENNY_RONINDOJO_ELECTRUM_ONION="${APP_ELECTRS_RPC_HIDDEN_SERVICE:-}"
fi
[[ "$APP_DENNY_RONINDOJO_ELECTRUM_ONION" =~ ^[a-z2-7]{56}\.onion$ ]] || APP_DENNY_RONINDOJO_ELECTRUM_ONION=""
export APP_DENNY_RONINDOJO_BATCH_SUPPORT APP_DENNY_RONINDOJO_ELECTRUM_ONION

# Mempool is optional. Only read its public hostname if the app is installed
# and Umbrel remote Tor access is enabled. Never read or mount its Tor keys.
APP_DENNY_RONINDOJO_MEMPOOL_INSTALLED=false
APP_DENNY_RONINDOJO_MEMPOOL_ONION=""
if [[ -f "${UMBREL_ROOT}/app-data/mempool/umbrel-app.yml" ]]; then
  APP_DENNY_RONINDOJO_MEMPOOL_INSTALLED=true
  if [[ "${REMOTE_TOR_ACCESS:-false}" == true ]]; then
    APP_DENNY_RONINDOJO_MEMPOOL_ONION="$(cat "${EXPORTS_TOR_DATA_DIR}/app-mempool/hostname" 2>/dev/null || true)"
    [[ "$APP_DENNY_RONINDOJO_MEMPOOL_ONION" =~ ^[a-z2-7]{56}\.onion$ ]] || APP_DENNY_RONINDOJO_MEMPOOL_ONION=""
  fi
fi
export APP_DENNY_RONINDOJO_MEMPOOL_INSTALLED APP_DENNY_RONINDOJO_MEMPOOL_ONION
APP_DENNY_RONINDOJO_EXPLORER="${APP_DENNY_RONINDOJO_MEMPOOL_ONION:-mempoolhqx4isw62xs7abwphsq7ldayuidyx2v2oethdhhj6mlo2r6ad.onion}"
if [[ -z "$APP_DENNY_RONINDOJO_MEMPOOL_ONION" ]]; then
  case "$APP_DENNY_RONINDOJO_CHAIN" in
    testnet|testnet4|signet) APP_DENNY_RONINDOJO_EXPLORER+="/$APP_DENNY_RONINDOJO_CHAIN" ;;
  esac
fi
export APP_DENNY_RONINDOJO_EXPLORER

# Umbrel also sources this file when other apps depend on this one. Derive
# credentials using the app being exported, independent of the calling app.
_ronin_seed="app-${EXPORTS_APP_ID}-seed"
export APP_DENNY_RONINDOJO_API_KEY="$(derive_entropy "$_ronin_seed-dojo-api-key")"
export APP_DENNY_RONINDOJO_ADMIN_KEY="$(derive_entropy "$_ronin_seed-dojo-admin-key")"
export APP_DENNY_RONINDOJO_DOJO_JWT="$(derive_entropy "$_ronin_seed-dojo-jwt")"
export APP_DENNY_RONINDOJO_DB_PASSWORD="$(derive_entropy "$_ronin_seed-dojo-db-user")"
export APP_DENNY_RONINDOJO_DB_ROOT_PASSWORD="$(derive_entropy "$_ronin_seed-dojo-db-root")"
unset _ronin_seed
